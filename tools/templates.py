"""HTML for static, independently addressable library items."""

import os
import json
import re
import xml.etree.ElementTree as ET
from html import escape as h

SITE = os.environ.get("ARCHIVE_URL", "https://profound-fudge-383fc8.netlify.app").rstrip("/")
if not re.fullmatch(r"https://[A-Za-z0-9.-]+", SITE):
    raise ValueError("ARCHIVE_URL must be an HTTPS origin")
NAME = "The Human History Archive"


def link(path, label):
    return f'<a href="{h(path)}">{h(label)}</a>'


def page(item, body, nav, preview):
    title, summary = h(item["title"]), h(item["summary"])
    canonical = SITE + "/" + item["url"]
    schema = {
        "@context": "https://schema.org",
        "@type": item["schema"],
        "name": item["title"],
        "description": item["summary"],
        "url": canonical,
        "inLanguage": "en",
    }
    if item.get("author"):
        schema["author"] = {
            "@type": "Organization" if item.get("organization") else "Person",
            "name": item["author"],
        }
    if item["schema"] == "Article":
        schema["headline"] = item["title"]
    if item["schema"] == "Book":
        schema["inLanguage"] = item["language"]
        schema["bookEdition"] = item["id"]
        schema["isBasedOn"] = item["source"]
    if item.get("published"):
        schema.update(datePublished=item["published"], dateModified=item["revised"])
    extra = (
        '<meta name="robots" content="noindex,nofollow">'
        if preview or item["id"] == "shelf"
        else f'<link rel="canonical" href="{canonical}">'
    )
    if item.get("socialImage"):
        schema["image"] = SITE + "/" + item["socialImage"]
        extra += f'<meta property="og:image" content="{h(schema["image"])}">'
    structured = json.dumps(schema, ensure_ascii=False).replace("<", "\\u003c")
    label = " · Review copy" if item.get("status") == "review" else ""
    reader = ""
    if item["kind"] in ("Article", "Document", "Book"):
        reader = f' data-work="{h(item["id"])}" data-title="{title}" data-kind="{item["kind"]}"'
    return f'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="../archive-icon.svg">
<title>{title} | {NAME}</title>
<meta name="description" content="{summary}">
<meta name="twitter:card" content="summary"><meta property="og:site_name" content="{NAME}">
<meta property="og:title" content="{title}"><meta property="og:description" content="{summary}">
<meta property="og:type" content="{"article" if item["schema"] == "Article" else "website"}">
<meta property="og:url" content="{canonical}">{extra}
<script type="application/ld+json">{structured}</script>
<link rel="stylesheet" href="../publishing.css"><script defer src="../reading.js"></script>
</head><body class="edition"{reader}>
<a class="skip" href="#text">Skip to text</a>
<header><a href="../index.html">{NAME}</a><nav aria-label="Archive">{nav}</nav></header>
<main id="text"><article>
<div class="kicker">{h(item["kind"])}{label}</div>
<h1>{title}</h1>
{body}
</article></main>
<footer>{link("../index.html#about", "Sources, rights and editorial standards")} · {h(item["id"])}</footer>
</body></html>
'''


def figure(image):
    return f'''<figure><img src="{h(image["file"])}" alt="{h(image["alt"])}" loading="lazy">
<figcaption>{h(image["caption"])} · {h(image.get("creator") or "Creator unknown")}
 · {link(image["source"], image["institution"])} · {h(image["rights"])} ({h(image["jurisdiction"])})</figcaption></figure>'''


def attribution(row):
    byline = " · ".join(h(v) for v in (row["author"], row.get("date"), row["period"]) if v)
    if row.get("credit"):
        byline += " · " + h(row["credit"])
    published = "Published " + row["published"] if row.get("published") else "Unpublished"
    return f"""<p class="byline">{byline}<br>{published} · Revised {h(row["revised"])}</p>"""


def edition_notice(ed):
    terms = link("../" + ed["licensePath"] + "#" + ed.get("licenseAnchor","pg-footer-heading"), "Full Project Gutenberg License")
    copy = link(ed["source"], "Get the source eBook free")
    notice = h(ed["notice"]).replace(
        "www.gutenberg.org", link("https://www.gutenberg.org", "www.gutenberg.org")
    )
    return f"""<aside class="source-notice">
<h2>Source edition and licence</h2>
<p>{h(ed["sourceCredit"])}</p>
<p><strong>{terms}</strong> · {copy}</p>
<p>{notice}</p>
<details><summary>Read the full licence here</summary>
<div style="white-space:pre-wrap">{h(ed["licenseText"])}</div></details></aside>"""


def story(row, citations, images, editions):
    intro = f'<p class="standfirst">{h(row["intro"])}</p>'
    if row["kind"] == "Document":
        paragraphs = re.split(r"\n[ \t]*\n", row["text"])
        text = "".join("<p>" + h(p) + "</p>" for p in paragraphs)
        body = attribution(row) + f'<p class="label">{row["minutes"]} min read</p>' + intro + f'<div class="transcript">{text}</div>'
    else:
        firsthand = row.get("format") == "first-person"
        body = f'<p class="standfirst">{h(row["subtitle"])}</p>'
        if firsthand:
            body += f'<p class="byline">{h(row["date"])} · {row["minutes"]} min read</p>'
            intro = f'<p class="label"><em>{h(row["intro"])}</em></p>'
        else:
            body += attribution(row)
            body += f'<p class="label">{row["minutes"]} min read · Original commentary</p>'
        if row.get("featuredImage"):
            body += figure(images[row["featuredImage"]])
        body += intro
        for section in row["sections"]:
            key = section["citation"]
            ref = link("#" + key, "Source " + str(row["citations"].index(key) + 1))
            body += f"<h2>{h(section['heading'])}</h2>"
            if firsthand:
                for pos, passage in enumerate(section["passages"]):
                    body += f'<blockquote class="selection" cite="../{h(citations[key]["path"])}">'
                    body += "".join(f"<p>{h(para)}</p>" for para in passage)
                    body += "</blockquote>"
                    if pos + 1 < len(section["passages"]) or section.get("cutAfter"):
                        body += (
                            '<div class="cut" role="note" aria-label="Passage omitted">[…]</div>'
                        )
            else:
                body += "".join(f"<p>{h(para)}</p>" for para in section["paragraphs"])
                if section.get("quote"):
                    body += f"<blockquote><p>{h(section['quote'])}</p><cite>{h(citations[key]['label'])}</cite></blockquote>"
                body += f'<p class="label">{ref}</p>'
            if section.get("image"):
                body += figure(images[section["image"]])
        if firsthand:
            label = "Read the diary in this edition →" if row["id"]=="fire-and-household" else "Read the source passage →"
            body += (
                '<p class="label">'
                + link(
                    "../" + citations[row["citations"][0]]["path"],
                    label,
                )
                + "</p>"
            )
            body += attribution(row)
        body += '<p class="label">' + h(" · ".join(row["regions"] + row["categories"])) + "</p>"
    for ident in row.get("images", []):
        body += figure(images[ident])
    sources = dict.fromkeys(citations[k].get("edition") for k in row["citations"])
    notices = [editions[k] for k in sources if k and editions[k].get("licensePath")]
    if notices:
        body = '<p class="label"><a href="#reading-sources">Sources and licence</a></p>' + body
    body += '<aside id="reading-sources"><h2>Sources and editorial notes</h2><ol>'
    for key in row["citations"]:
        c = citations[key]
        pointer = "../" + c["path"] if c.get("path") else c["source"]
        body += f'<li id="{key}">{link(pointer, c["label"])}'
        if c.get("edition"):
            edition = editions[c["edition"]]
            body += " · " + link(edition["source"], edition["institution"] + " " + edition["id"])
        body += "</li>"
    body += f"</ol><p>{h(row['verification'])}</p><p>{h(row['rights'])}</p></aside>"
    return body + "".join(edition_notice(ed) for ed in notices)


def contents(chapters):
    entries = []
    for c in chapters:
        jumps = "".join(
            "<li>" + link(heading["href"], heading["title"]) + "</li>"
            for heading in c.get("headings", [])
        )
        entries.append(
            "<li>"
            + link(c["href"], c["title"])
            + ("<ul>" + jumps + "</ul>" if jumps else "")
            + "</li>"
        )
    return '<h2 id="contents">Contents</h2><ol>'  + "".join(entries) + "</ol>"


def book(row):
    text = f'<p class="standfirst">{h(row["author"])}</p><p>{h(row["summary"])}</p>'
    if row.get("path"):
        text += (
            "<p>"
            + link("../" + row["path"] + "/index.html", "Open the original contents page")
            + "</p>"
        )
    text += '<aside id="sources">' + link(row["source"], row["institution"]) + " · " + h(row["editionDate"])
    for role in ("editors", "translators"):
        if row.get(role):
            text += f"<p>{role.title()} · {h(', '.join(row[role]))}</p>"
    text += "<p>" + h(row["rights"]) + " · " + h(row["verification"]) + "</p></aside>"
    if row.get("withheldImages"):
        text += '<p class="label">'+link("#"+row["licenseAnchor"],"Full Project Gutenberg License")+'</p>'
        text += '<p class="label">'+h(row["notice"])+'</p>'
    text += contents(row["chapters"])
    if not row.get("path"):
        for i, chapter in enumerate(row["chapters"]):
            if "markup" in chapter:
                part = ET.tostring(
                    ET.fromstring(chapter["markup"]), encoding="unicode", method="html"
                )
            else:
                part = "<pre>" + h(chapter["text"]) + "</pre>"
            jumps = [link("#contents", "Back to contents")]
            if i:
                jumps.insert(0, link(row["chapters"][i-1]["href"], "Previous part"))
            if i+1 < len(row["chapters"]):
                jumps.append(link(row["chapters"][i+1]["href"], "Next part"))
            text += f'<section class="imported" id="{chapter["id"]}"><nav>{" ".join(jumps)}</nav>{part}<nav>{" ".join(jumps)}</nav></section>'
        text += "".join(figure(img) for img in row["images"])
    return text


def listings(rows):
    return "".join(
        f"""<section class="teaser"><div class="kicker">{h(x["period"])} · {h(x["author"])}{" · Review copy" if x["status"]=="review" else ""}</div>
<h2>{link(x["url"].split("/")[-1], x["title"])}</h2><p>{h(x["summary"])}</p></section>"""
        for x in rows
    )
