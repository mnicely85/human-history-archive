"""Create a checked, static site. Only explicit preview builds include review copies."""

import argparse
import hashlib
import json
import re
import shutil
import xml.etree.ElementTree as ET
from datetime import date, datetime
from math import ceil
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory

import artwork
from import_book import RASTER, TAGS
from seo import NAME, SITE, book_metadata, crawl_files, metadata, public_build
from navigation import assets, masthead
from permissions import check_reading
from templates import library, reading_directory, book, link, listings, page, sample_list, story
from validate import (
    COMPLETE,
    CONTENT,
    ROOT,
    check_links,
    duplicates,
    fields,
    geography,
    inventory,
    period_check,
    read,
    release,
    require,
    safe,
    unique,
    url,
    validate_image,
    verify_text,
)


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def asset(image, folder, pages, *, review_copy=False):
    validate_image(image, review_copy=review_copy)
    filename = safe(image["file"])
    require(Path(filename).name == filename and Path(filename).suffix in RASTER, filename)
    dest = pages / filename
    if dest.exists():
        require(dest.read_bytes() == (folder / filename).read_bytes(), "Image filename conflict")
    else:
        shutil.copyfile(folder / filename, dest)


def copy_facsimile(row, folder, pages):
    # Only the reviewed page range of this exact edition is supported.
    require(row["id"] == "chesney-1921", "Unknown scan")
    scans = [scan for part in row["chapters"] for scan in part["scans"]]
    require([scan["number"] for scan in scans] == list(range(5, 187)), "Scan order mismatch")
    journal = json.loads((folder / "journal.json").read_text())
    section = unique(row["chapters"])["part-5"]
    require([s["number"] for s in section["scans"]] == list(range(21, 77)),
            "Unexpected journal scan range")
    require([entry["page"] for entry in journal] == list(range(1, 57)),
            "Missing or reordered journal page")
    paragraphs = []
    for entry in journal:
        text = entry["paragraphs"]
        require(isinstance(text, list) and text and all(isinstance(p, str) and p.strip() for p in text),
                "Empty journal page")
        require(isinstance(entry["continues"], bool), "Invalid paragraph break")
        if entry["continues"]:
            require(paragraphs, "Journal cannot begin with a continuation")
            paragraphs[-1] += " " + text[0]
            text = text[1:]
        paragraphs.extend(text)
    section["journal"] = journal
    breaks = json.loads((folder / "reading-breaks.json").read_text())
    for page, starts in breaks.items():
        entry = journal[int(page) - 1]
        for start in starts:
            require(sum(p.count(start) for p in entry["paragraphs"]) == 1,
                    f"Review journal reading break on page {page}: {start}")
        entry["breaks"] = starts
    dest = pages / row["id"]
    dest.mkdir()
    credit = (row["title"] + "\nEdited by E. Alfred Jones, The Ohio State University, 1921."
              "\nPart I, printed pages 1–56. " + row["source"] + "\n" + row["rights"]
              + "\nThe Human History Archive · Machine-assisted transcription. Check quotations "
              "against the scans. Running heads, page numbers and editorial notes omitted. "
              "Line breaks and superscripts normalized.")
    (dest / "journal.txt").write_text("\n\n".join([credit, *paragraphs]) + "\n")
    for name, checksum in [("original.pdf", row["sha256"])] + [
        (str(scan["number"]) + ".jpg", scan["sha256"]) for scan in scans
    ]:
        data = (folder / name).read_bytes()
        require(hashlib.sha256(data).hexdigest() == checksum, "Changed scan " + name)
        (dest / name).write_bytes(data)


def imported(row, folder, pages, *, preview=False):
    fields(
        row,
        "work",
        "source",
        "institution",
        "editionDate",
        "type",
        "language",
        "regions",
        "chapters",
    )
    url(row["source"])
    date.fromisoformat(row["editionDate"])
    require(
        row["completeness"] in ("original", "supplied", "volume", "abridged", "excerpt"),
        "Unknown completeness",
    )
    require(row["chapterCount"] == len(row["chapters"]), "Missing imported chapter")
    if row.get("facsimile"):
        copy_facsimile(row, folder, pages)
    images = unique(row["images"])
    for image in images.values():
        asset(image, folder, pages, review_copy=preview and row["status"]=="review")
        if row.get("readingSample"):
            require(hashlib.sha256((folder / image["file"]).read_bytes()).hexdigest() ==
                    Path(image["file"]).stem, "Changed illustration")
    filenames = {image["file"]: image for image in images.values()}
    for part in unique(row["chapters"]).values():
        fields(part, "title")
        require(re.fullmatch("part-[0-9]+", part["id"]), "Invalid part ID")
        part["href"] = "#" + part["id"]
        if row.get("facsimile"):
            fields(part, "scans")
            continue
        if "markup" not in part:
            fields(part, "text")
            continue
        tree = ET.fromstring(part["markup"])
        for el in tree.iter():
            require(
                el.tag in TAGS
                and set(el.attrib)
                <= {
                    "id",
                    "alt",
                    "lang",
                    "dir",
                    "colspan",
                    "rowspan",
                    "title",
                    "start",
                    "value",
                    "href",
                    "src",
                },
                "Unreviewed HTML",
            )
            if el.get("href") and not el.get("href").startswith("#"):
                url(el.get("href"))
            if el.tag == "a" and el.get("href") and not "".join(el.itertext()).strip():
                el.set("aria-label", "Source cross-reference " + el.get("href"))
            if el.tag == "img":
                el.set("loading", "lazy")
                require(el.get("src") in filenames, "Missing image")
                image = filenames[el.get("src")]
                if el.get("id"):
                    image.setdefault("sourceAnchor", el.get("id"))
                if image.get("width") and image.get("height"):
                    for dimension in ("width", "height"):
                        el.set(dimension, str(int(image[dimension])))
                if not el.get("alt"):
                    el.set("alt", filenames[el.get("src")]["alt"])
        part["markup"] = ET.tostring(tree, encoding="unicode")
    return row


def assemble(dest, preview):
    pages = dest / "pages"
    pages.mkdir()
    for file in (
        "archive-icon.svg",
        "navigation.css",
        "navigation.js",
        "index.html",
        "reading.js",
        "reading.css",
        "reader-ui.css",
        "publishing.css",
        "discovery.js",
        "short-reads.js",
    ):
        shutil.copyfile(ROOT / file, dest / file)
    home = dest / "index.html"
    public = public_build(preview)
    site = metadata({
        "@context": "https://schema.org", "@type": "WebSite", "name": NAME,
        "description": "History, told by those who lived it. Read firsthand accounts for free.",
        "url": SITE + "/",
    }, public)
    home.write_text(home.read_text().replace("</head>", site + assets("") + "</head>").replace("<!--masthead-->", masthead(home=True)))
    chapters = []
    # Existing archive material keeps its URLs and its unresolved notices.
    # New catalogue entries and calendar data need an explicit sign-off.
    baseline = read("legacy-ids")

    def reviewed(name, rows):
        original = set(baseline[name])
        require(original <= rows.keys(), "Missing legacy " + name)
        for key, row in rows.items():
            if key not in original:
                fields(row, "approvedBy", "source")
                url(row["source"])
                require(row.get("rightsChecked") is True, "Unreviewed " + key)
        return rows

    records = reviewed("records", unique(read("records")))
    authors = unique(read("authors"))
    works = unique(read("works"))
    editions = reviewed("editions", unique(read("editions")))
    places = unique(read("places"))
    periods = unique(read("periods"))
    subjects = unique(read("collections"))
    citations = unique(read("citations"))
    events = reviewed("events", unique(read("events")))
    images = unique(read("illustrations"))
    readings = reviewed("readings", read("readings"))
    for warning in duplicates(records.values()):
        print("Review:", warning)
    for point in places.values():
        geography(point)
        if point["evidence"] == "Legacy approximate catalogue point":
            require(
                [point["latitude"], point["longitude"]]
                == baseline["coordinates"].get(point["record"]),
                "New coordinates need source evidence",
            )
        record = records[point["record"]]
        require("latitude" not in record, "Duplicate record location")
        require(point["region"] == record["region"], "Mismatched region")
        record.update(latitude=point["latitude"], longitude=point["longitude"])
    for record in records.values():
        fields(
            record,
            "title",
            "creator",
            "url",
            "period",
            "region",
            "event_date",
            "date_created",
            "verification_status",
            "rights_note",
            "full_text_status",
            "source_type",
            "record_kind",
        )
        url(record["url"])
        period_check(record, periods)
        require("latitude" in record, "Missing location decision")
    for ident, reading in readings.items():
        require(ident in records, ident)
        url(reading["url"])
        for key in ("image", "book", "section"):
            if reading.get(key):
                require((ROOT / safe(reading[key].split("#")[0])).is_file(), "Missing " + key)
    for image in images.values():
        if image["status"] == "legacy":
            require((ROOT / safe(image["path"])).is_file(), image["id"])
            url(image["source"])
    dates = {}
    for ann in reviewed("anniversaries", unique(read("anniversaries"))).values():
        datetime.strptime("2000-" + ann["date"], "%Y-%m-%d")
        require(ann["event"] in events and ann["event"] not in dates, ann["id"])
        dates[ann["event"]] = ann["date"]
    timeline = []
    for event in events.values():
        rec = records[event["record"]]
        fields(event, "year", "title")
        require(type(event["year"]) is int and event["year"] != 0, "Invalid event date")
        require(event["location"] in places, event["id"])
        # The start of an event can fall outside the period of its parent collection.
        period_check(dict(event, period=event.get("period", rec["period"])), periods)
        timeline.append([event["year"], dates.get(event["id"], ""), event["title"], rec["id"]])
    require(timeline == sorted(timeline, key=lambda e: e[0]), "Timeline out of sequence")

    for ed in editions.values():
        fields(ed, "editionDate", "source", "institution", "rights", "jurisdiction", "verification")
        url(ed["source"])
        work = works[ed["work"]]
        period_check(work, periods)
        require(work["record"] in records, "Missing book record")
        author = authors[work["author"]]["name"]
        ed.update(
            author=author,
            period=work["period"],
            regions=work["regions"],
            type=work["type"],
            chapters=inventory(ed),
            status="legacy",
            records=[work["record"]],
        )
        if ed.get("licensePath"):
            fields(ed, "sourceCredit")
            terms = ET.parse(ROOT / safe(ed["licensePath"])).find(".//{*}footer")
            require(terms is not None, "Missing Gutenberg footer")
            # The supplied Gutenberg edition quotes its required notice in §1.E.1.
            notice = terms.find("{*}blockquote")
            require(notice is not None, "Missing Gutenberg notice")
            ed["notice"] = " ".join("".join(notice.itertext()).split())
            marker = terms.find('./*[@id="project-gutenberg-license"]')
            require(marker is not None, "Missing Gutenberg licence")
            start = list(terms).index(marker)
            ed["licenseText"] = "\n\n".join("".join(el.itertext()).strip() for el in terms[start:])
        unique(ed["chapters"])
        for part in ed["chapters"]:
            part["href"] = "../" + part["href"]
        folder = ROOT / ed["path"]
        # Copy only declared edition assets plus the existing web contents page.
        target = dest / ed["path"]
        target.mkdir()
        manifest = ET.parse(folder / "content.opf")
        for name in [
            "index.html",
            "content.opf",
            *(e.get("href") for e in manifest.findall(".//{*}item")),
        ]:
            out = target / safe(name)
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(folder / name, out)
        chapters.extend(book_metadata(dest, ed, public))

    evidence = {}
    for key, item in unique(read("calendar")).items():
        require(key not in events and key.startswith("event-"), "Invalid additional event")
        require(item["status"] in ("review", "approved"), "Unknown calendar status")
        if item["status"] == "approved":
            fields(item, "approvedBy", "source")
            url(item["source"])
        elif not preview:
            continue
        fields(item, "locator", "path", "record", "title")
        require(item["rightsChecked"] is True, key)
        day = date.fromisoformat(item["date"])
        path = safe(item["path"])
        parent = next(e for e in editions.values() if item["record"] in e["records"])
        require(path.startswith(parent["path"]+"/") and path.endswith(".xhtml"), key)
        source = " ".join("".join(ET.parse(ROOT / path).getroot().itertext()).split())
        require(item["locator"] in source and str(day.year) in item["locator"], key)
        evidence[key] = [path, item["locator"], item["status"]]
        events[key] = item
        timeline.append([day.year, day.isoformat()[5:], item["title"], item["record"]])
    ordered = sorted(zip(events,timeline),key=lambda pair:pair[1][0])
    keys, timeline = zip(*ordered)
    mapping = {e["path"]:[e["id"],e["title"]] for e in editions.values()}
    with (dest / "reading.js").open("a") as script:
        script.write("libraryReader.start(" + json.dumps(mapping) + ");\n")
    # IDs remain reserved even while an editor is working on a draft.
    reserved = set(editions) | {"articles", "documents", "books", "shelf", "about"}

    def eligible(path):
        row = json.loads(path.read_text())
        require(row["id"] not in reserved, "Duplicate ID " + row["id"])
        reserved.add(row["id"])
        if release(row, preview):
            return row

    permissions = read("permissions")
    selection_sources = {p["edition"] for p in permissions.values() if p.get("selectionOnly")}
    # A citation can be verified against a review EPUB without exporting the book or its files.
    citation_only = set()
    for path in sorted(CONTENT.glob("imports/*/book.json")):
        row = eligible(path)
        if not row and path.parent.name in selection_sources:
            row = json.loads(path.read_text())
            require(row["status"] == "review" and row["id"] == path.parent.name
                    and row["rightsChecked"] is True, "Unchecked reference edition")
            citation_only.add(row["id"])
        if row:
            period_check(row, periods)
            if row["id"] in citation_only:
                editions[row["id"]] = row
            else:
                editions[row["id"]] = imported(row, path.parent, pages, preview=preview)
            if row.get("withheldImages"):
                # Some Gutenberg editions put enlarged illustrations after the licence.
                last, = [part for part in row["chapters"]
                         if f'id="{part["id"]}-pg-footer"' in part["markup"]]
                footer = ET.fromstring(last["markup"]).find(f'.//*[@id="{last["id"]}-pg-footer"]')
                marker = last["id"] + "-project-gutenberg-license"
                start = list(footer).index(footer.find(f'./*[@id="{marker}"]'))
                row.update(licensePath=None if row["id"] in citation_only else "pages/"+row["id"]+".html",
                           licenseAnchor=last["id"]+"-pg-footer-heading",
                           sourceCredit=" · ".join([row["author"],row["title"],row["id"]]+row["translators"]+row["editors"]),
                           notice=" ".join("".join(footer.find("blockquote").itertext()).split()),
                           licenseText="\n\n".join("".join(el.itertext()) for el in footer[start:]))

    items = []
    for kind, group in [("Article", "articles"), ("Document", "documents")]:
        for path in sorted((CONTENT / group).glob("*.json")):
            row = eligible(path)
            if not row:
                continue
            fields(row, "date", "citations", "period", "subjects", "intro")
            if row.get("year") is None:
                fields(row, "dateNote")
            if not row["locations"]:
                fields(row, "locationNote")
            require(len(set(row["citations"])) == len(row["citations"]), "Repeated source ID")
            period_check(row, periods)
            row.update(
                kind=kind,
                schema="Article" if kind == "Article" else "DigitalDocument",
                summary=row.get("subtitle") or row["intro"],
                url="pages/" + row["id"] + ".html",
            )
            for c in row["citations"]:
                cite = citations[c]
                fields(cite, "label")
                if cite.get("edition"):
                    require(
                        cite["edition"] in editions
                        and cite["path"].startswith(editions[cite["edition"]].get("path", "pages") + "/"),
                        c,
                    )
                    verify_text(cite, cite["locator"], editions)
                else:
                    url(cite["source"])
            check_reading(row, citations, editions, permissions)
            used = list(row.get("images", [])) + [row.get("featuredImage")]
            if kind == "Article":
                fields(row, "subtitle", "sections")
                words = len(row["intro"].split())
                for section in row["sections"]:
                    fields(section, "heading", "citation")
                    c = section["citation"]
                    require(c in row["citations"], "Unlisted source")
                    used.append(section.get("image"))
                    if row.get("format") == "first-person":
                        fields(section, "passages")
                        last = 0
                        for passage in section["passages"]:
                            text = " ".join(passage)
                            position = verify_text(citations[c], text, editions)
                            require(position >= last, "Overlapping or reordered selections")
                            last = position + len(text)
                            words += len(text.split())
                        continue
                    fields(section, "paragraphs")
                    if section.get("quote"):
                        verify_text(citations[c], section["quote"])
                    words += len(" ".join(section["paragraphs"]).split()) + len(
                        section.get("quote", "").split()
                    )
                row["minutes"] = ceil(words / 200)
            else:
                fields(row, "text", "type")
                row["minutes"] = ceil(len(row["text"].split()) / 200)
                if citations[row["citations"][0]].get("path"):
                    verify_text(citations[row["citations"][0]], row["text"])
            for ident in filter(None, used):
                asset(images[ident], CONTENT / "images", pages)
            if row.get("featuredImage"):
                row["socialImage"] = "pages/" + images[row["featuredImage"]]["file"]
            row["regions"] = [places[k]["region"] for k in row["locations"]]
            if not row["regions"] and row["books"]:
                row["regions"] = editions[row["books"][0]]["regions"]
            row["categories"] = [subjects[k]["title"] for k in row["subjects"]]
            row["records"] = sorted(
                set(row.get("catalogue", []))
                | {places[k]["record"] for k in row["locations"]}
                | {events[k]["record"] for k in row["events"]}
            )
            require(set(row["records"]) <= records.keys(), "Unknown catalogue record")
            if set(row["books"]) & citation_only:
                require(set(row["books"]) == {permissions[row["id"]]["edition"]},
                        "Selection must reference its own edition")
                row["books"] = []
            items.append(row)

    labels = {
        "original": "Complete work",
        "supplied": "Complete supplied edition",
        "volume": "Single volume of a multi-volume work",
        "abridged": "Abridged edition",
        "excerpt": "Excerpt",
    }
    # Only link to public URLs. Never expose a review-only chapter path in the release.
    for cite in citations.values():
        if cite.get("edition") in citation_only:
            cite["source"] = editions[cite["edition"]]["source"]
            cite.pop("path")
    books = [ed for key, ed in editions.items() if key not in citation_only]
    synopses = read("synopses")
    for ed in books:
        ed.update(
            synopsis=synopses.get(ed["id"], ""),
            kind="Book",
            schema="Book",
            url="pages/" + ed["id"] + ".html",
            summary=labels[ed["completeness"]] + " · " + ed["type"] + ". " + ed.get("note", ""),
        )
    all_items = unique(items + books)
    featured = all_items.get("born-a-freeman")
    if featured and featured["status"] == "approved":
        card = f"""<a class="lead-story" href="{escape(featured['url'])}">
<span class="eyebrow">Featured short read · {featured['minutes']} min read</span>
<h2>{escape(featured['title'])}</h2>
<span class="lead-byline">{escape(featured['author'])} · {escape(featured['date'])}</span>
<p>{escape(featured['subtitle'])}.</p>
<span class="lead-action">Read his account <span aria-hidden="true">→</span></span></a>"""
        home.write_text(home.read_text().replace("<!--featured-reading-->", card))
    groups = [
        ("articles", "Short Reads", "Article"),
        ("documents", "Documents", "Document"),
        ("books", "Books", "Book"),
    ]
    hubs = []
    for key, title, kind in groups:
        rows = [row for row in all_items.values() if row["kind"] == kind]
        # Keep navigation intact even when a collection has no public items.
        require(key not in all_items, "Reserved slug " + key)
        hubs.append(
            dict(
                id=key,
                title=title,
                kind="Browse",
                schema="CollectionPage",
                summary="Browse " + title.lower() + " in The Human History Archive.",
                url="pages/" + key + ".html",
                members=sorted(rows, key=lambda x: x.get("published") or "", reverse=True),
            )
        )
    # Provide ordinary crawlable links even before discovery.js runs.
    directory = " · ".join(link(hub["url"], hub["title"]) for hub in hubs if hub["id"] != "documents")
    home.write_text(home.read_text().replace(
        '<footer class="footer">',
        '<footer class="footer"><nav aria-label="Reading collections">' + directory + '</nav>',
    ))
    for key, title, schema, body in [
        ("shelf","My shelf","WebPage",'<p>Progress and bookmarks stay in this browser on this device. They do not automatically sync. Clearing site data removes them.</p><div id="shelf" tabindex="-1"></div>'),
        ("about","About the archive","AboutPage",(ROOT / "about.html").read_text()),
    ]:
        entry = dict(id=key,title=title,url="pages/"+key+".html",schema=schema,kind="Archive",
                     summary=title+" · The Human History Archive")
        (dest / entry["url"]).write_text(page(entry,body,masthead(current=key),not public))
    for hub in hubs:
        if hub["id"] == "articles":
            hub["summary"] = "Browse short historical readings by era, author and reading time."
            body = reading_directory(hub["members"], periods)
        else:
            body = (library if hub["id"] == "books" else listings)(hub["members"]) or "<p>No published items in this collection yet.</p>"
        (dest / hub["url"]).write_text(page(hub, body, masthead(current=hub["id"]), not public))
    for row in all_items.values():
        if row["kind"] == "Book":
            samples = [i for i in items if i["kind"] == "Article" and row["id"] in i["books"]]
            body = book(row, all_items.get(row.get("readingSample")), samples)
        else:
            body = story(row, citations, images, editions, all_items)
        related = []
        for key in row.get("related", []) + row.get("books", []):
            require(key in all_items, "Missing related item " + key)
            related.append(key)
        for other in items:
            if row["id"] in other.get("books", []) or row["id"] in other.get("related", []):
                related.append(other["id"])
        links = [
            link(all_items[k]["url"].split("/")[-1], all_items[k]["title"])
            for k in dict.fromkeys(related)
        ]
        for k in row.get("events", []):
            links.append(link("../index.html#" + k, "Timeline · " + events[k]["title"]))
        for k in row.get("locations", []):
            if places[k]["latitude"] is not None:
                links.append(link("../index.html#" + k, "Map · " + places[k]["region"]))
        if links:
            body += (
                "<aside><h2>Explore further</h2>"
                + "".join("<p>" + a + "</p>" for a in links)
                + "</aside>"
            )
        (dest / row["url"]).write_text(page(row, body, masthead(current={"Article":"articles","Book":"books"}.get(row["kind"])), not public))

    summaries = [
        {
            k: v
            for k, v in x.items()
            if k
            in {
                "id",
                "title",
                "kind",
                "url",
                "author",
                "period",
                "regions",
                "categories",
                "records",
                "summary",
                "type",
                "minutes",
                "published",
                "status",
                "completeness",
            }
        }
        for x in all_items.values()
    ]
    full = [b for b in books if b["completeness"] in COMPLETE]
    # Use the checked edition only when its selection is included in this build.
    for item in items:
        grant = permissions.get(item["id"], {})
        if grant.get("gutenberg"):
            for key in item["catalogue"]:
                records[key]["url"] = grant["source"]
                records[key]["full_text_status"] = "Short Read available. Full edition at Project Gutenberg."
    artwork.catalogue(readings, records, books, all_items)
    counts = dict(
        records=len(records),
        completeWorks=len({b["work"] for b in full}),
        editions=len(books),
        articles=sum(x["kind"] == "Article" for x in items),
        documents=sum(x["kind"] == "Document" for x in items),
        excerpts=sum(not x.get("book") and not x.get("sourceOnly") for x in readings.values())
        + sum(e["completeness"] == "excerpt" for e in books),
        collections=sum(x["record_kind"] == "Discovery collection" for x in records.values()),
    )
    js = dict(
        eventKeys=keys,
        eventSources=evidence,
        placeRecords={k: v["record"] for k, v in places.items()},
        data=list(records.values()),
        periods=list(periods),
        periodYears={k: p["label"] for k, p in periods.items()},
        readingTexts=readings,
        events=timeline,
        publicationIndex=summaries,
        statistics=counts,
        previewBuild=preview,
    )
    (pages / "data.js").write_text(
        "// Generated by tools/build.py\n"
        + "".join(f"const {k} = {json.dumps(v, ensure_ascii=False)};\n" for k, v in js.items())
    )
    write_json(pages / "search.json", summaries)
    write_json(pages / "statistics.json", counts)
    write_json(
        pages / "chapters.json",
        {
            b["id"]: [{k: c[k] for k in ("id", "title", "href")} for c in b["chapters"]]
            for b in books
        },
    )
    paths = ["", "pages/about.html"] + [x["url"] for x in [*hubs, *all_items.values()] if x.get("status") != "review"]
    if preview:
        # Keep the selection list off the public site and sitemap.
        samples = [b for b in books if b.get("readingSample") in all_items]
        if samples:
            entry = dict(id="new-readings", kind="Library", title="Four voices from the archive",
                         schema="CollectionPage", status="review", url="pages/new-readings.html",
                         summary="Four historical readings and their source editions")
            (pages / "new-readings.html").write_text(
                page(entry, sample_list(samples, all_items), masthead(), True))
    crawl_files(dest, paths + chapters, public)
    embedded_covers = artwork.prepare(dest, books)
    check_links(dest, embedded_covers)
    return counts


def build(preview=False):
    dest = ROOT / ("preview" if preview else "dist")
    with TemporaryDirectory(dir=ROOT) as temp:
        output = Path(temp)
        counts = assemble(output, preview)
        if dest.exists():
            require((dest / "pages/data.js").is_file(), "Refusing to replace an unrelated folder")
            shutil.rmtree(dest)
        output.rename(dest)
    print(dest.name, counts)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--preview", action="store_true", help="Include rights-checked review copies")
    build(cli.parse_args().preview)
