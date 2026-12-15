"""Stage a book outside the public tree. Nothing is approved by importing."""

import argparse
import hashlib
import json
import posixpath
import re
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET
from zipfile import ZipFile

RASTER = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
TAGS = HEADINGS | set(
    "p div section article blockquote pre br hr span em strong b i u s small sup sub "
    "abbr cite code ol ul li dl dt dd nav aside footer header table caption tbody "
    "thead tfoot tr td th figure figcaption a img q time address".split()
)


def relative(parent, href):
    path = posixpath.normpath(posixpath.join(posixpath.dirname(parent), unquote(href)))
    if path.startswith(("/", "../")) or path == ".." or "\\" in path:
        raise ValueError(f"Unsafe resource path {href}")
    return path


def package(read):
    container = ET.fromstring(read("META-INF/container.xml"))
    opf = relative("", container.find(".//{*}rootfile").get("full-path"))
    root = ET.fromstring(read(opf))
    files = {e.get("id"): relative(opf, e.get("href")) for e in root.findall(".//{*}item")}
    spine = [files[i.get("idref")] for i in root.findall(".//{*}itemref")]
    metadata = {}
    for field in (
        "title",
        "creator",
        "contributor",
        "date",
        "publisher",
        "identifier",
        "rights",
        "language",
    ):
        metadata[field] = [e.text for e in root.findall(".//{*}metadata/{*}" + field)]
    # Retain source navigation separately from the authoritative reading order.
    metadata["contents"] = []
    for item in root.findall(".//{*}item"):
        if (
            "nav" in item.get("properties", "").split()
            or item.get("media-type") == "application/x-dtbncx+xml"
        ):
            nav = ET.fromstring(read(files[item.get("id")]))
            for el in nav.findall(".//{*}a"):
                metadata["contents"].append(["".join(el.itertext()), el.get("href")])
            for el in nav.findall(".//{*}navPoint"):
                metadata["contents"].append(
                    [el.findtext("./{*}navLabel/{*}text"), el.find("./{*}content").get("src")]
                )
    return spine, metadata


def html_parts(files, read, folder, encoding):
    from lxml import html

    # No script, form, remote image or style imports. Unsupported semantics
    # are reported to the editor. Source markup is never served directly.
    docs = {}
    for name in files:
        source = read(name).decode(encoding)
        if name.endswith((".xhtml", ".xml")):
            # Parse XML as XML to preserve empty anchors and adjacent text.
            tree = ET.fromstring(source)
            for node in tree.iter():
                node.tag = node.tag.split("}")[-1]
                if node.tag == "svg" and len(node) == 1 and node[0].tag.endswith("}image"):
                    node.tag = "img"
                    node.set("src", node[0].get("{http://www.w3.org/1999/xlink}href"))
                    node.remove(node[0])
            tree = html.document_fromstring(ET.tostring(tree, encoding="unicode", method="html"))
        else:
            tree = html.document_fromstring(source)
        for el in tree.xpath("//body//script|//body//style|//object|//iframe|//form|//template"):
            raise ValueError(f"{name}: review embedded {el.tag} before importing")
        docs[name] = tree
    targets = {name: f"part-{i}" for i, name in enumerate(files, 1)}
    chapters, images = [], {}
    for name, tree in docs.items():
        ident = targets[name]
        title = tree.findtext(".//title") or tree.findtext(".//h1") or name
        body = tree.find("body")
        if body is None:
            raise ValueError("Missing HTML body")
        body.tag = "div"
        for el in list(body.iter()):
            if not isinstance(el.tag, str):
                el.drop_tree()
                continue
            if el.tag not in TAGS:
                raise ValueError(f"Unsupported markup in {name}: {el.tag}")
            attrs = dict(el.attrib)
            el.attrib.clear()
            anchor = attrs.get("id") or attrs.get("name")
            if anchor:
                el.set("id", ident + "-" + anchor)
            for attr in ("lang", "dir", "colspan", "rowspan", "title", "start", "value"):
                if attr in attrs:
                    el.set(attr, attrs[attr])
            if el.tag == "a" and attrs.get("href"):
                link = attrs["href"]
                u = urlsplit(link)
                if u.scheme in ("https", "http"):
                    el.set("href", link)
                elif not u.scheme and not u.netloc:
                    dest = relative(name, u.path) if u.path else name
                    if dest not in targets:
                        raise ValueError(f"Unresolved link {link} in {name}")
                    el.set(
                        "href",
                        "#" + targets[dest] + ("-" + unquote(u.fragment) if u.fragment else ""),
                    )
                else:
                    raise ValueError(f"Unsupported link {link}")
            if el.tag == "img":
                src = relative(name, attrs["src"])
                ext = PurePosixPath(src).suffix.lower()
                if ext not in RASTER:
                    raise ValueError(f"Image requires review: {src}")
                if src not in images:
                    data = read(src)
                    asset = hashlib.sha256(data).hexdigest() + ext
                    (folder / asset).write_bytes(data)
                    caption = el.getparent().findtext("figcaption") or ""
                    images[src] = dict(
                        id="image-" + hashlib.sha256(src.encode()).hexdigest()[:16],
                        file=asset,
                        original=src,
                        caption=caption,
                        alt=attrs.get("alt", ""),
                        rights=None,
                        category=None,
                        creator=None,
                        date=None,
                        title=None,
                        institution=None,
                        source=None,
                        jurisdiction=None,
                        description=None,
                        status="draft",
                        rightsChecked=False,
                    )
                el.set("src", images[src]["file"])
                el.set("alt", attrs.get("alt", ""))
        headings = []
        for i, heading in enumerate(el for el in body.iter() if el.tag in HEADINGS):
            label = " ".join(heading.text_content().split())
            if not label:
                continue
            if not heading.get("id"):
                heading.set("id", f"{ident}-heading-{i}")
            headings.append(dict(title=label, href="#" + heading.get("id")))
        chapters.append(
            dict(
                id=ident,
                title=title.strip(),
                origin=name,
                headings=headings,
                markup=html.tostring(body, encoding="unicode", method="xml"),
            )
        )
    return chapters, list(images.values())


def stage(source, folder, encoding="utf-8-sig"):
    from lxml import html

    folder.mkdir(parents=True, exist_ok=False)
    ext = source.suffix.lower()
    meta, illustrations = {}, []
    if ext == ".epub":
        with ZipFile(source) as z:
            if sum(x.file_size for x in z.infolist()) > 256 * 1024**2:
                raise ValueError("Large archive requires manual review")
            files, meta = package(z.read)
            chapters, illustrations = html_parts(files, z.read, folder, encoding)
    elif ext in (".html", ".htm", ".xhtml"):

        def read(name):
            path = (source.parent / name).resolve()
            if not path.is_relative_to(source.parent.resolve()):
                raise ValueError("Asset outside source directory")
            return path.read_bytes()

        chapters, illustrations = html_parts([source.name], read, folder, encoding)
        doc = html.document_fromstring(read(source.name).decode(encoding).split("?>", 1)[-1])
        meta = {node.get("name"): node.get("content") for node in doc.xpath("//meta[@name]")}
        meta["title"] = doc.findtext(".//title")
    elif ext == ".txt":
        text = source.read_bytes().decode(encoding)
        split = re.split(r"(?im)(?=^(?:chapter|book|part)\s+(?:[ivxlcdm]+|\d+)\b)", text)
        chapters = [
            dict(id=f"part-{i}", title=t.strip().split("\n")[0][:100], text=t)
            for i, t in enumerate(filter(None, split), 1)
        ]
    else:
        raise ValueError("Expected .epub, .html, .xhtml, .htm or .txt")
    if not chapters:
        raise ValueError("Empty work")
    book = dict(
        id=folder.name,
        work=None,
        title=None,
        author=None,
        originalTitle=None,
        originalPublication=None,
        editionDate=None,
        editors=[],
        translators=[],
        language=None,
        originalLanguage=None,
        period=None,
        regions=[],
        type=None,
        institution=None,
        source=None,
        rights=None,
        jurisdiction=None,
        completeness=None,
        status="draft",
        rightsChecked=False,
        verification=None,
        published=None,
        revised=None,
        related=[],
        events=[],
        locations=[],
        sourceMetadata=meta,
        images=illustrations,
        chapters=chapters,
        chapterCount=len(chapters),
        sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
    )
    (folder / "book.json").write_text(json.dumps(book, indent=2, ensure_ascii=False) + "\n")
    return book


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--encoding", default="utf-8-sig")
    args = cli.parse_args()
    book = stage(args.source, args.folder, args.encoding)
    print(f"Staged draft with {len(book['chapters'])} parts and {len(book['images'])} images")
