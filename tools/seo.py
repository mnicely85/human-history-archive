"""Search metadata for generated pages and preserved book files."""
import json
from navigation import assets, book_header
import os
import xml.etree.ElementTree as ET
from html import escape

SITE = "https://humanhistoryarchive.com"
NAME = "The Human History Archive"
NETLIFY_HOST = "profound-fudge-383fc8.netlify.app"
NOINDEX = '<meta name="robots" content="noindex,nofollow" />'


def public_build(preview):
    # Never enable review content just because this is a branch deployment.
    default = "unknown" if os.getenv("NETLIFY") else "production"
    return not preview and os.getenv("CONTEXT", default) == "production"


def metadata(schema, public, kind="website"):
    url = escape(schema["url"])
    title = escape(schema["name"])
    description = escape(schema["description"])
    if schema["@type"] == "WebSite":
        schema["publisher"] = {"@type": "Organization", "url": SITE + "/", "name": NAME}
    else:
        schema["isPartOf"] = {"@type": "WebSite", "url": SITE + "/", "name": NAME}
    # JSON also lives inside XHTML, where bare ampersands are invalid.
    data = json.dumps(schema, ensure_ascii=False).replace("<", "\\u003c").replace("&", "\\u0026")
    robots = f'<link rel="canonical" href="{url}" />' if public else NOINDEX
    image = ""
    if schema.get("image"):
        src = escape(schema["image"])
        image = f'<meta property="og:image" content="{src}" /><meta name="twitter:image" content="{src}" />'
    return f'''{robots}
<meta property="og:site_name" content="{NAME}" />
<meta property="og:title" content="{title}" />
<meta property="og:description" content="{description}" />
<meta property="og:type" content="{kind}" />
<meta property="og:url" content="{url}" />
<meta name="twitter:card" content="summary" />
<meta name="twitter:title" content="{title}" />
<meta name="twitter:description" content="{description}" />
{image}<script type="application/ld+json">{data}</script>'''


def book_metadata(root, edition, public):
    """Add reversible metadata and navigation to build output only."""
    paths = []
    folder = root / edition["path"]
    # The same heading may recur in different files in a collected edition.
    spine = ET.parse(folder / "content.opf")
    files = {i.get("id"): i.get("href") for i in spine.findall(".//{*}item")}
    parts = [files[i.get("idref")] for i in spine.findall(".//{*}itemref")]
    numbers = {part: n for n, part in enumerate((p for p in parts if "wrap" not in p), 1)}
    for path in sorted(folder.iterdir()):
        if path.suffix not in (".html", ".xhtml"):
            continue
        original = path.read_bytes()
        anchor = b"</title>" if path.name == "index.html" else b"</head>"
        cut = original.index(anchor) + (len(anchor) if path.name == "index.html" else 0)
        block = NOINDEX
        if public:
            if path.name == "index.html":
                # An alternate contents page for the same supplied edition.
                block = f'<link rel="canonical" href="{SITE}/pages/{edition["id"]}.html" />'
            elif path.name in numbers:
                xml = ET.fromstring(original)
                if xml.find(".//{*}footer") is None:
                    relative = path.relative_to(root).as_posix()
                    paths.append(relative)
                    title = " ".join(xml.findtext(".//{*}title", "").split())
                    name = edition["title"]
                    if title and title != name:
                        name += " · " + title
                    name += f" · Part {numbers[path.name]}"
                    description = f'{name} by {edition["author"]}. Read the supplied edition with chapter navigation and source credits.'
                    schema = {
                        "@context": "https://schema.org", "@type": "WebPage",
                        "name": name, "description": description, "url": SITE + "/" + relative,
                        "mainEntity": {"@type": "Book", "name": edition["title"],
                                       "url": SITE + "/pages/" + edition["id"] + ".html"},
                    }
                    block = f'<meta name="description" content="{escape(description)}" />' + metadata(schema, True)
        insert = ("<!--archive-seo-->" + block + assets("../") + "<!--/archive-seo-->").encode()
        path.write_bytes(original[:cut] + insert + original[cut:])
        book_header(path)
    return paths


def crawl_files(root, paths, public):
    if not public:
        # Robots must be able to fetch the noindex directive.
        (root / "robots.txt").write_text("User-agent: *\nAllow: /\n")
        (root / "_headers").write_text("/*\n  X-Robots-Tag: noindex, nofollow\n")
        return
    (root / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
    (root / "_redirects").write_text("".join(
        f"{scheme}://{NETLIFY_HOST}/* {SITE}/:splat 301!\n" for scheme in ("https", "http")
    ))
    sitemap = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for path in paths:
        ET.SubElement(ET.SubElement(sitemap, "url"), "loc").text = SITE + "/" + path
    ET.ElementTree(sitemap).write(root / "sitemap.xml", encoding="utf-8", xml_declaration=True)
