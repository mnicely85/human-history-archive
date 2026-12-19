"""HTML for static, independently addressable library items."""

import re
import xml.etree.ElementTree as ET
from html import escape as h

from artwork import licence
from covers import DESIGNS, cover_url
from navigation import assets
from seo import NAME, SITE, metadata


def link(path, label):
    return f'<a href="{h(path)}">{h(label)}</a>'


def page(item, body, nav, preview):
    title, summary = h(item["title"]), h(item["summary"])
    heading = f'<h1>{title}</h1>'
    if item['id'] in DESIGNS:
        heading = f'<div class="binding"><img alt="Archive cover" src="{cover_url(item)}" width="480" height="720">{heading}</div>'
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
    if item.get("socialImage"):
        schema["image"] = SITE + "/" + item["socialImage"]
    public = not preview and item["id"] != "shelf" and item.get("status") != "review"
    extra = metadata(schema, public, "article" if item["schema"] == "Article" else "website")
    label = " · Review copy" if item.get("status") == "review" else ""
    reader = ""
    if item["kind"] in ("Article", "Document", "Book"):
        reader = f' data-work="{h(item["id"])}" data-title="{title}" data-kind="{item["kind"]}"'
    if item["id"] == "articles":
        extra += '<script defer src="../short-reads.js"></script>'
    return f'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="../archive-icon.svg">
<title>{title} | {NAME}</title>
<meta name="description" content="{summary}">
{extra}
<link rel="stylesheet" href="../publishing.css">{assets("../")}<script defer src="../reading.js"></script>
</head><body class="edition"{reader}>
<a class="skip" href="#text">Skip to text</a>
{nav}
<main id="text"><article>
<div class="kicker">{h("Short read" if item["kind"] == "Article" else item["kind"])}{label}</div>
{heading}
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
    destination = ("../" + ed["licensePath"] + "#" + ed.get("licenseAnchor","pg-footer-heading")
                   if ed.get("licensePath") else "#source-licence")
    terms = link(destination, "Full Project Gutenberg License")
    copy = link(ed["source"], "Get the source eBook free")
    return f"""<aside class="source-notice">
<h2>Source edition and licence</h2>
<p>{h(ed["sourceCredit"])}</p>
<p><strong>{terms}</strong> · {copy}</p>
<details id="source-licence"><summary>Read the full licence here</summary>
<div style="white-space:pre-wrap">{h(ed["licenseText"])}</div></details></aside>"""


def prominent_notice(ed):
    notice = h(ed["notice"]).replace(
        "www.gutenberg.org", link("https://www.gutenberg.org", "www.gutenberg.org")
    )
    return (f'<details class="licence-opening" open><summary>Project Gutenberg notice</summary>'
            f'<p class="label">{notice} <a href="#source-licence">Full licence</a></p></details>')


def passage_path(citation):
    if not citation.get("path"):
        return citation["source"]
    path = citation["path"]
    if citation.get("anchor"):
        return "../" + path.split("#")[0] + "#" + citation["anchor"]
    return "../" + path


# Editorial pairings are suggestions only. Resolve against the selected build.
FOLLOW_ON = {
    "born-a-freeman": "learning-to-read", "learning-to-read": "equiano-at-sea",
    "equiano-at-sea": "born-a-freeman", "the-sea": "caesars-gaul",
    "caesars-gaul": "what-i-learned", "what-i-learned": "the-sea",
    "road-from-kerman": "ships-of-india", "ships-of-india": "road-from-kerman",
    "chesney-crossing": "printers-apprentice", "printers-apprentice": "chesney-crossing",
    "sutters-mill": "fort-donelson", "fort-donelson": "shells-over-petersburg",
    "shells-over-petersburg": "fort-donelson", "fire-and-household": "pepys-to-coventry",
    "pepys-to-coventry": "fire-and-household", "plague-in-london": "fire-and-household",
    "evelyn-vesuvius": "pliny-rescue", "byron-from-gibraltar": "evelyn-vesuvius",
    "orders-after-dark": "mother-seacole", "mother-seacole": "orders-after-dark",
    "last-day-on-endurance": "the-sea",
    "baldwin-enlists": "sapper-on-the-plain",
    "sapper-on-the-plain": "dawson-crossing",
    "dawson-crossing": "scott-back-to-the-line",
    "scott-back-to-the-line": "bean-trench-raid",
    "bean-trench-raid": "costello-parade",
    "costello-parade": "baldwin-enlists",
    "rosher-in-cloud": "bean-trench-raid",
    "finzi-rouen": "henderson-train",
    "henderson-train": "thurstan-hospital",
    "thurstan-hospital": "mother-seacole",
    "bedes-two-visions": "star-in-the-west",
    "star-in-the-west": "bedes-two-visions",
    "chesnut-sumter": "shells-over-petersburg",
    "darkness-at-misenum": "evelyn-vesuvius",
    "pliny-rescue": "darkness-at-misenum",
    "domitians-court": "tacitus-after-nero",
    "tacitus-after-nero": "josephus-war",
    "josephus-war": "caesars-gaul",
    "eastman-autumn": "what-i-learned",
    "evelyn-london-burning": "fire-and-household",
    "florence-in-plague": "plague-in-london",
    "plague-at-byzantium": "florence-in-plague",
    "gordon-on-the-nile": "graham-rio",
    "graham-rio": "gordon-on-the-nile",
    "grandys-free-papers": "born-a-freeman",
    "herodotus-at-tyre": "road-from-kerman",
    "kemble-infirmary": "grandys-free-papers",
    "letters-from-mafeking": "sale-cabul",
    "park-at-sego": "gordon-on-the-nile",
    "pigafetta-pacific": "last-day-on-endurance",
    "rowlandson-third-remove": "sale-cabul",
    "sale-cabul": "the-sea",
    "sullivan-white-pass": "last-day-on-endurance",
    "woolman-bill-of-sale": "grandys-free-papers",
}


def onward(row, citation, items):
    path = passage_path(citation)
    target = items.get(FOLLOW_ON.get(row["id"]))
    links = []
    if citation.get("edition") in items and path.startswith("../"):
        links.append(f'<a href="{h(path)}">Continue in the book →<small>Read the source passage</small></a>')
    if target and target["status"] == "approved":
        links.append(f'<a href="{h(target["id"])}.html">Read another account →'
                     f'<small>{h(target["title"])} · {h(target["author"])} · {target["minutes"]}&nbsp;min&nbsp;read</small></a>')
    else:
        links.append(link("articles.html", "Read another account →"))
    if not path.startswith("../"):
        links.append(link(path, "Open source edition on Project Gutenberg"))
    return '<nav class="next-reading" aria-label="Keep reading">' + "".join(links) + '</nav>'


def selection_paragraph(para, plain_text):
    text = h(para)
    if plain_text:
        text = re.sub(r"_([^_]+)_", r"<em>\1</em>", text)
        if para.startswith(("[Sidenote:", "[Footnote ", "[Illustration:")):
            return f'<details><summary>Edition note</summary><p>{text}</p></details>'
    return f"<p>{text}</p>"


def story(row, citations, images, editions, items):
    sources = dict.fromkeys(citations[k].get("edition") for k in row["citations"])
    notices = [editions[k] for k in sources if k and editions[k].get("licenseText")]
    if row.get("externalNotice"):
        notices.append(row["externalNotice"])
    source_label = "Sources and licence" if notices else "Sources and notes"
    body = (f'<div class="story-author">{h(row["author"])} · {h(row["date"])}</div>'
            f'<div class="story-tools">{row["minutes"]} min read <a href="#reading-sources">{source_label}</a></div>')
    body += "".join(prominent_notice(ed) for ed in notices)
    # Keep content warnings and context that affects interpretation before the text.
    upfront = row.get("contextFirst") or row["id"] in {"equiano-at-sea", "shells-over-petersburg", "ships-of-india",
                            "evelyn-vesuvius", "fort-donelson", "pepys-to-coventry"}
    intro = f'<p class="label"><em>{h(row["intro"])}</em></p>'
    if upfront:
        body += intro
    if row["kind"] == "Document":
        paragraphs = re.split(r"\n[ \t]*\n", row["text"])
        text = "".join("<p>" + h(p) + "</p>" for p in paragraphs)
        body += f'<div class="transcript">{text}</div>'
    else:
        firsthand = row.get("format") == "first-person"
        if not firsthand:
            body += '<p class="label">Original commentary</p>'
        if row.get("featuredImage"):
            body += figure(images[row["featuredImage"]])
        for section in row["sections"]:
            key = section["citation"]
            ref = link("#" + key, "Source " + str(row["citations"].index(key) + 1))
            if section["heading"] != row["date"]:
                body += f"<h2>{h(section['heading'])}</h2>"
            if firsthand:
                for pos, passage in enumerate(section["passages"]):
                    body += f'<blockquote class="selection" cite="{h(passage_path(citations[key]))}">'
                    body += "".join(selection_paragraph(para, "mirror" in citations[key]) for para in passage)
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
    body += onward(row, citations[row["citations"][0]], items)
    if row.get("editionPortrait"):
        edition = editions[row["books"][0]]
        image, = [im for im in edition["images"] if im["id"] == row["editionPortrait"]]
        portrait = edition["id"] + ".html#" + image["sourceAnchor"]
        body += '<p class="edition-portrait">' + link(portrait, "View the portrait in the book") + '</p>'
    for ident in row.get("images", []):
        body += figure(images[ident])
    body += '<aside id="reading-sources" tabindex="-1"><h2>Sources and editorial notes</h2>'
    body += attribution(row)
    if row.get("subtitle"):
        body += f'<p>{h(row["subtitle"])}</p>'
    if not upfront:
        body += intro
    if row["kind"] == "Article":
        body += '<p class="label">' + h(" · ".join(row["regions"] + row["categories"])) + "</p>"
    body += '<ol>'
    for key in row["citations"]:
        c = citations[key]
        pointer = passage_path(c)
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


def journal_text(entries):
    # Keep paragraphs continuous across printed pages, including page references.
    paragraphs = []
    for entry in entries:
        n = entry["page"]
        marker = (f'<a class="page-ref" id="journal-{n}" href="#scan-{n+20}" '
                  f'aria-label="View scan and notes for page {n}">{n}</a> ')
        for pos, paragraph in enumerate(entry["paragraphs"]):
            # Keep the transcription and download intact. Only the screen layout
            # adds space at the reviewed phrases, never by guessing punctuation.
            cuts = sorted(paragraph.index(start) for start in entry.get("breaks", [])
                          if start in paragraph)
            chunks = [h(paragraph[a:b]) for a, b in zip([0, *cuts], [*cuts, None])]
            if pos == 0:
                index = 1 if 0 in cuts else 0
                chunks[index] = marker + chunks[index]
            text = '<span class="reading-break"></span>'.join(chunks)
            if pos == 0 and entry["continues"]:
                paragraphs[-1] += " " + text
            else:
                paragraphs.append(text)
    jumps = " ".join(
        f'<a href="#journal-{n}" aria-label="Go to printed page {n}">{n}</a>'
        for n in range(1, 57)
    )
    return (
        '<p class="label">Machine-assisted transcription of the 1921 edition. '
        'Select a page number to check the scan and editorial footnotes. '
        'Names, dates and abbreviations may contain errors.</p>'
        '<details class="journal-pages"><summary>Go to a printed page</summary>'
        f'<div>{jumps}</div></details>'
        '<label class="break-choice"><input type="checkbox" checked> '
        'Add reading breaks within long paragraphs</label>'
        '<div class="journal-text">' + "".join(f"<p>{p}</p>" for p in paragraphs) + '</div>'
        '<p class="label">End of Chesney’s journal · ' + link("#part-6", "Additional notes")
        + ' · ' + link("#part-5", "Back to the start") + '</p>'
        '<h3>Journal scans and footnotes</h3>'
    )


def scan_section(row, chapter):
    parts = [f'<h2>{h(chapter["title"])}</h2>']
    if "journal" in chapter:
        parts.append(journal_text(chapter["journal"]))
    for scan in chapter["scans"]:
        n = scan["number"]
        label = f"PDF page {n}" if n < 21 else f"Page {n-20} · PDF page {n}"
        if "journal" in chapter:
            label = link(f"#journal-{n-20}", f"Return to text · page {n-20}") + f" · PDF page {n}"
        src = f'{row["id"]}/{n}.jpg'
        parts.append(f"""<figure class="scan" id="scan-{n}">
<figcaption>{label} · {link(src, "Open full size")}</figcaption>
<img loading="lazy" decoding="async" width="{scan["width"]}" height="{scan["height"]}"
src="{src}" alt="PDF page {n} of the 1921 Chesney edition" />""")
        if scan["ocr"]:
            parts.append(f"""<details><summary>Machine transcription · may contain errors</summary>
<div>{h(scan["ocr"])}</div></details>""")
        parts.append('</figure>')
    return "".join(parts)


def reading_layout(tree):
    """Add visual gaps in dense prose, preserving every text node in order."""
    for div in tree.iter("div"):
        if len(div) == 1 and div[0].tag == "br" and not "".join(div.itertext()).strip():
            div.set("class", "spacer")
    for paragraph in tree.iter("p"):
        # Avoid changing links, emphasis, verse and inline notes.
        for i, node in reversed(list(enumerate([paragraph, *paragraph]))):
            text = node.tail if i else node.text
            if not text or len(text) < 750:
                continue
            start = 0
            splits = []
            for match in re.finditer(r'''[.!?]["”]?(\s+)(?=["“A-Z])''', text):
                end = match.end()
                if end - start < 440 or len(text) - end < 150:
                    continue
                if re.search(r"\b(?:[A-Z]|St|Mr|Mrs|Dr|Col|Gen|Maj|Capt|Lieut|Rev|No|Esq)\.$",
                             text[:match.start(1)]):
                    continue
                splits.append(end)
                start = end
            for cut in reversed(splits):
                gap = ET.Element("span", {"class": "prose-gap"})
                gap.tail = text[cut:]
                text = text[:cut]
                paragraph.insert(i, gap)
            if i:
                node.tail = text
            else:
                node.text = text
    return tree


def sample_list(books, items):
    rows = []
    for book in sorted(books, key=lambda b: items[b["readingSample"]]["year"]):
        sample = items[book["readingSample"]]
        rows.append(f"""<section class="sample">
<p class="kicker">{sample['year']} · {sample['minutes']} min read</p>
<h2>{link(sample['id']+'.html', sample['title'])}</h2>
<p>{h(sample['subtitle'])}</p>
<p class="label">{link(book['id']+'.html', book['title'])}</p>
</section>""")
    return '<p class="standfirst">Choose a short reading or open the edition beneath it.</p>' + "".join(rows)


def book(row, sample=None, samples=()):
    text = f'<p class="standfirst">{h(row["author"])}</p><p>{h(row["summary"])}</p>'
    if row.get("readingSample"):
        actions = [link("#part-2", "Start reading"), link("#contents", "Contents")]
        if sample:
            actions.append(link(sample["id"] + ".html", f'{sample["minutes"]}-minute excerpt'))
        text += '<p class="volume-links">' + " · ".join(actions) + '</p>'
    elif samples:
        text += '<div class="volume-links">' + " · ".join(
            link(s["id"] + ".html", f'{s["title"]} · {s["minutes"]} min read') for s in samples
        ) + '</div>'
    if row.get("facsimile"):
        text += '<p class="scanLinks">' + link("#part-5", "Start Chesney’s journal →")
        text += ' · <a download href="chesney-1921/journal.txt">Download journal text</a>'
        text += " · " + link(row["id"] + "/original.pdf", "Full PDF · 190 pages, 9.9 MB") + "</p>"
        text += ('<p class="label">The reader shows PDF pages 5–186. The full PDF includes the '
                 'outer leaves and library markings. The reading text omits running heads and footnotes. '
                 'Line breaks, spacing and superscripts have been normalized. '
                 'Each scan includes its original machine transcription.</p>')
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
    if row.get("path"):
        text += licence(row)
    if row["id"] in DESIGNS:
        omissions = {
            "pg-4367": "Binding photographs are withheld.",
            "pg-4361": "The spine photograph is withheld.",
            "pg-20203": "The printer’s device is withheld. Braces have been typeset.",
            "pg-57306": "The publisher’s device is withheld.",
        }
        text += '<p class="label">Cover designed for this archive. ' + omissions.get(row['id'], '') + '</p>'
    if row.get("withheldImages"):
        text += '<p class="label">'+link("#"+row["licenseAnchor"],"Full Project Gutenberg License")+'</p>'
        text += '<p class="label">'+h(row["notice"])+'</p>'
    text += contents(row["chapters"])
    if not row.get("path"):
        for i, chapter in enumerate(row["chapters"]):
            if row.get("readingSample") and i == 0:
                text += '<p id="part-1" class="label">The separate EPUB cover was omitted. The text begins below.</p>'
                continue
            if row.get("facsimile"):
                part = scan_section(row, chapter)
            elif "markup" in chapter:
                tree = ET.fromstring(chapter["markup"])
                # The archive heading already names this book. Preserve the title page as a section.
                for title in tree.iter("h1"):
                    title.tag = "h2"
                if row.get("readingSample") or row.get("withheldImages"):
                    reading_layout(tree)
                part = ET.tostring(tree, encoding="unicode", method="html")
            else:
                part = "<pre>" + h(chapter["text"]) + "</pre>"
            jumps = [link("#contents", "Back to contents")]
            if i:
                jumps.insert(0, link(row["chapters"][i-1]["href"], "Previous part"))
            if i+1 < len(row["chapters"]):
                jumps.append(link(row["chapters"][i+1]["href"], "Next part"))
            text += f'<section class="imported" id="{chapter["id"]}"><nav>{" ".join(jumps)}</nav>{part}<nav>{" ".join(jumps)}</nav></section>'
        if row.get("readingSample"):
            text += '<p class="label">Retained illustrations appear in their original positions. '
            text += link(row["source"], "Source edition and credits") + '</p>'
        else:
            text += "".join(figure(img) for img in row["images"])
    return text


def library(rows):
    cards = []
    # Keep volumes together in the order of the first appearance of each title.
    groups = {}
    for row in rows:
        title = row["title"].rsplit(" · Volume ", 1)[0] if row.get("volumeLabel") else row["title"]
        groups.setdefault((row["author"], title), []).append(row)
    for row in (book for group in groups.values() for book in group):
        ident = row['id']
        if ident not in DESIGNS:
            cards.append(listings([row]))
            continue
        status = row.get("volumeLabel") or ("Volume I" if row["completeness"] == "volume" else "Complete work")
        if row['status'] == 'review':
            status += ' · Review copy'
        cards.append(f"""<a class="shelf-edition" href="{ident}.html">
<img src="{cover_url(row)}" alt="Archive cover" aria-hidden="true" width="480" height="720">
<div><span class="kicker">{status}</span><h2>{h(row['title'])}</h2>
<p>{h(row['author'])}</p></div>
<p class="shelf-synopsis">{h(row['synopsis'])}</p>
<span class="shelf-open">Open edition →</span></a>""")
    return '<div class="book-grid">' + ''.join(cards) + '</div>' if cards else ''


def listings(rows):
    return "".join(
        f"""<section class="teaser"><div class="kicker">{h(x["period"])} · {h(x["author"])}{" · Review copy" if x["status"]=="review" else ""}</div>
<h2>{link(x["url"].split("/")[-1], x["title"])}</h2><p>{h(x["summary"])}</p></section>"""
        for x in rows
    )


def reading_directory(rows, periods):
    era_options = "".join(
        f'<option value="{h(key)}">{h(key)} · {h(era["label"])}</option>'
        for key, era in periods.items() if any(r["period"] == key for r in rows)
    )
    groups = {key: [] for key in periods}
    for row in rows:
        minutes = row["minutes"]
        status = " · Review copy" if row["status"] == "review" else ""
        groups[row["period"]].append(f"""<section class="teaser" data-era="{h(row["period"])}" data-minutes="{minutes}" data-keywords="{h(" ".join([row["date"], *row["regions"], *row["categories"]]))}">
<div class="kicker">{h(row["date"])}{status}</div>
<h3>{link(row["id"] + ".html", row["title"])}</h3>
<p class="sr-credit">{h(row["author"])} · <strong>{minutes} min read</strong></p>
<p>{h(row["summary"])}</p></section>""")
    jumps, sections = [], []
    for era, cards in groups.items():
        if not cards:
            continue
        label = h(periods[era]["label"])
        ident = "era-" + re.sub("[^a-z0-9]+", "-", era.lower()).strip("-")
        jumps.append(f'<a href="#{ident}" aria-label="{h(era)}, {label}, {len(cards)} readings"><span>{h(era)}<small>{label}</small></span>'
                     f'<b>{len(cards)} →</b></a>')
        sections.append(f'<section class="era-group" id="{ident}" tabindex="-1">'
                        f'<div class="era-title"><h2>{h(era)} <small>{label}</small></h2>'
                        '<a class="era-return" href="#eras">↑ Eras</a></div>'
                        f'<div class="sr-grid">{"".join(cards)}</div>'
                        '<a class="era-return" href="#eras">↑ Browse eras</a></section>')
    return f"""<div class="short-directory">
<p class="standfirst">Firsthand accounts in 5–10 minutes, from the earliest era to the latest.</p>
<details id="eras"><summary>Browse Short Reads by era</summary>
<div class="era-jumps">{"".join(jumps)}</div></details>
<form hidden role="search" aria-label="Find a short read">
<label>Search<input type="search" placeholder="Title, author or subject" name="q"></label>
<label>Historical era<select name="era"><option value="">All eras</option>{era_options}</select></label>
<label>Reading time<select name="time"><option value="">Any length</option>
<option value="5-7">5–7 minutes</option><option value="8-10">8–10 minutes</option></select></label>
<button type="reset">Clear</button>
</form>
<div class="sr-count" role="status">{len(rows)} readings</div>
{"".join(sections)}</div>"""
