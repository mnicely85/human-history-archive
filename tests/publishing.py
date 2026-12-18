"""Regression tests for editorial gates, imports and generated pages."""

import json
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path("tools").resolve()))
import build
import artwork
from build import imported
from import_book import stage
from templates import book
from validate import (
    check_links,
    compact,
    duplicates,
    geography,
    period_check,
    read,
    release,
    unique,
    validate_image,
    verify_text,
)


class Safeguards(TestCase):
    def test_simulated_release(self):
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "editorial"
            shutil.copytree("content", source)
            path = Path(tmp) / "new.txt"
            path.write_text("Chapter I\nHello\nChapter II\nEnd")
            folder = source / "imports" / "test"
            item = stage(path, folder)
            item.update(
                status="approved",
                approvedBy="Test fixture",
                published="2000-01-01",
                revised="2000-01-01",
                title="Example",
                author="Test",
                work="test",
                source="https://example.org",
                institution="Test",
                editionDate="2000-01-01",
                type="Diary",
                language="en",
                regions=["Test"],
                period="Ancient World",
                completeness="supplied",
                rights="Test",
                rightsChecked=True,
                verification="Test",
                jurisdiction="US",
            )
            (folder / "book.json").write_text(json.dumps(item))
            output = Path(tmp) / "site"
            output.mkdir()
            with patch.object(build, "CONTENT", source):
                counts = build.assemble(output, False)
            self.assertEqual(counts["completeWorks"], 11)
            self.assertEqual(counts["articles"], 49)
            self.assertEqual(counts["documents"], 1)
            self.assertIn("Chapter II", (output / "pages/test.html").read_text())
            self.assertIn("fire-and-household.html", (output / "sitemap.xml").read_text())

    def test_review_copies_stay_private(self):
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "editorial"
            shutil.copytree("content", source)
            for path in [*source.glob("articles/*.json"), *source.glob("documents/*.json")]:
                row = json.loads(path.read_text())
                row.update(status="review", published=None)
                row.pop("approvedBy", None)
                path.write_text(json.dumps(row))
            for preview in (False, True):
                output = Path(tmp) / ("preview" if preview else "dist")
                output.mkdir()
                with patch.object(build, "CONTENT", source):
                    counts = build.assemble(output, preview)
                self.assertEqual(counts["articles"], 54 if preview else 0)
                self.assertEqual(counts["documents"], int(preview))
                for name in ("fire-and-household", "pepys-to-coventry"):
                    page = output / f"pages/{name}.html"
                    self.assertEqual(page.exists(), preview)
                    if preview:
                        self.assertFalse((output / "sitemap.xml").exists())
                    else:
                        self.assertNotIn(name, (output / "sitemap.xml").read_text())
                    for index in ("data.js", "search.json"):
                        self.assertEqual(name in (output / "pages" / index).read_text(), preview)
                    if preview:
                        self.assertIn("Review copy", page.read_text())

    def test_release_boundary(self):
        self.assertFalse(Path("dist/content").exists())
        self.assertFalse(Path("dist/.git").exists())
        for folder in ("preview", "dist"):
            for name in ("fire-and-household", "pepys-to-coventry"):
                url = f"pages/{name}.html"
                html = (Path(folder) / url).read_text()
                self.assertEqual("noindex" in html, folder == "preview")
                self.assertNotIn("Review copy", html)
                self.assertNotIn("Independent review pending", html)
                if folder == "dist":
                    self.assertIn(url, (Path(folder) / "sitemap.xml").read_text())
                self.assertIn(url, (Path(folder) / "pages/search.json").read_text())
            counts = json.loads(Path(folder + "/pages/statistics.json").read_text())
            self.assertEqual(
                counts,
                dict(
                    articles=54 if folder=="preview" else 49,
                    documents=1,
                    completeWorks=20 if folder=="preview" else 10,
                    editions=23 if folder=="preview" else 12,
                    collections=29,
                    records=102,
                    excerpts=1,
                ),
            )
            chapters = json.loads(Path(folder + "/pages/chapters.json").read_text())
            self.assertEqual(sum(map(len, chapters.values())), 716 if folder=="preview" else 510)
            self.assertEqual(len(chapters), 23 if folder=="preview" else 12)

    def test_review_inventory(self):
        production = Path("dist/pages/data.js").read_text()
        preview = Path("preview/pages/data.js").read_text()
        sitemap = Path("dist/sitemap.xml").read_text()
        for path in [*Path("content/articles").glob("*.json"),
                     *Path("content/imports").glob("*/book.json")]:
            item = json.loads(path.read_text())
            if item["status"] != "review":
                continue
            href = "pages/" + item["id"] + ".html"
            self.assertNotIn(href, production)
            self.assertNotIn(href, sitemap)
            self.assertFalse((Path("dist") / href).exists())
            self.assertIn(href, preview)
            page = (Path("preview") / href).read_text()
            self.assertIn("Review copy", page)
            self.assertIn("noindex", page)
            self.assertIn("The Ohio State University" if "chesney-1921" in item.get("books", []) else "Project Gutenberg", page)
        for root in ("dist", "preview"):
            self.assertFalse(list(Path(root).rglob("northup-frontispiece.jpg")))

    def test_new_readings(self):
        from lxml import html
        import hashlib
        pages = Path("dist/pages")
        self.assertFalse((pages / "new-readings.html").exists())
        directory = html.parse("preview/pages/new-readings.html")
        self.assertEqual(len(directory.xpath('//section[@class="sample"]')), 4)
        for number, count in [(57306, 17), (4361, 23), (8901, 19), (41218, 4)]:
            book = read(f"imports/pg-{number}/book")
            article = read("articles/" + book["readingSample"])
            doc = html.parse(str(pages / (book["id"] + ".html")))
            excerpt = html.parse(str(pages / (article["id"] + ".html")))
            for entry in (book, article):
                self.assertEqual(entry["status"], "approved")
                self.assertIn(entry["id"] + ".html", Path("dist/sitemap.xml").read_text())
            for withheld in book["withheldImages"]:
                self.assertFalse((pages / withheld).exists())
            self.assertEqual(len(book["images"]), count)
            self.assertEqual(book["completeness"] == "volume", number in (8901, 41218))
            for im in book["images"]:
                binary = pages / im["file"]
                self.assertEqual(im["status"], "approved")
                if 'pages/' + im['file'] in artwork.HOLDS:
                    self.assertFalse(binary.exists())
                    self.assertFalse(doc.xpath('//img[@src=$name]', name=im["file"]))
                    continue
                self.assertEqual(hashlib.sha256(binary.read_bytes()).hexdigest(), binary.stem)
                self.assertTrue(doc.xpath('//img[@src=$name and @alt]', name=im["file"]))
            self.assertTrue(doc.xpath('//div[contains(@id,"project-gutenberg-license")]'))
            sample = excerpt.xpath('//blockquote[@class="selection"]/p')
            quote = compact(" ".join(p.text_content() for p in sample))
            self.assertTrue(1000 <= len(quote.split()) <= 2000)
            anchor = doc.xpath('//*[@id=$name]', name=f"sample-{number}")[0]
            self.assertTrue(quote.startswith(compact(anchor.text_content())))
            self.assertTrue(excerpt.xpath('//a[@href=$href]', href=f"../pages/pg-{number}.html#sample-{number}"))

    def test_scan_gate(self):
        import hashlib
        row = read("imports/chesney-1921/book")
        self.assertEqual(row["status"], "approved")
        self.assertIn("https://humanhistoryarchive.com/pages/chesney-1921.html", Path("dist/sitemap.xml").read_text())
        self.assertIn("chesney-1921", Path("dist/pages/search.json").read_text())
        folder = Path("dist/pages/chesney-1921")
        self.assertEqual(hashlib.sha256((folder / "original.pdf").read_bytes()).hexdigest(), row["sha256"])
        self.assertEqual(len(list(folder.glob("*.jpg"))), 182)

    def test_journal_text(self):
        from lxml import html
        source = read("imports/chesney-1921/journal")
        doc = html.parse("dist/pages/chesney-1921.html")
        pages = doc.xpath('//div[@class="journal-text"]//a')
        self.assertEqual([p.get("href") for p in pages], [f"#scan-{n}" for n in range(21, 77)])
        for n, marker in enumerate(pages, start=1):
            self.assertEqual(marker.get("id"), f"journal-{n}")
            self.assertTrue(doc.xpath(f'//*[@id="scan-{n+20}"]//a[@href="#journal-{n}"]'))
            marker.drop_tree()
        rendered = [compact(p.text_content()) for p in doc.xpath('//div[@class="journal-text"]/p')]
        self.assertEqual(compact(" ".join(rendered)),
                         compact(" ".join(p for row in source for p in row["paragraphs"])))
        download = Path("dist/pages/chesney-1921/journal.txt").read_text()
        self.assertEqual(download.strip().split("\n\n")[1:], rendered)
        self.assertTrue(rendered[0].startswith("I was born in the townland of Dunclug"))
        self.assertTrue(rendered[-1].endswith("most things unsuited."))
        self.assertNotIn("THE JOURNAL OF ALEXANDER CHESNEY", download)
        self.assertNotIn("^", download)
        self.assertNotIn("I was born in the townland of Dunclug", Path("dist/pages/data.js").read_text())

    def test_calendar_evidence(self):
        from datetime import date, datetime

        production = Path("dist/pages/data.js").read_text()
        preview = Path("preview/pages/data.js").read_text()
        for row in read("calendar"):
            stamp = re.sub(r"(?<=\d)(st|nd|rd|th)\b", "", row["locator"])
            stamp = stamp.replace(" of ", " ").replace(",", "")
            fmt = "%d %B %Y" if stamp[0].isdigit() else "%B %d %Y"
            self.assertEqual(datetime.strptime(stamp, fmt).date(), date.fromisoformat(row["date"]))
            self.assertIn(row["id"], preview)
            self.assertEqual(row["id"] in production, row["status"] == "approved")

    def test_pepys_attribution(self):
        from lxml import html

        edition = unique(read("editions"))["pg-4200"]
        footer = ET.parse(edition["licensePath"]).find(".//{*}footer")
        terms = list(footer)
        start = terms.index(footer.find('./*[@id="project-gutenberg-license"]'))
        full = " ".join("".join(el.itertext()) for el in terms[start:])
        notice = "".join(footer.find("{*}blockquote").itertext())
        for name in ("fire-and-household", "pepys-to-coventry"):
            page = html.fromstring(Path(f"dist/pages/{name}.html").read_text())
            source, = page.xpath('//aside[@class="source-notice"]')
            self.assertIn(edition["sourceCredit"], source.text_content())
            self.assertIn(compact(notice), compact(page.xpath('//p[a[@href="#source-licence"]]')[0].text_content()))
            self.assertEqual(compact(full), compact(source.find("details/div").text_content()))
            links = source.xpath(".//a/@href")
            self.assertIn(edition["source"], links)
            self.assertIn("../" + edition["licensePath"] + "#pg-footer-heading", links)

    def test_approval(self):
        row = read("articles/fire-and-household")
        self.assertTrue(release(row, False))
        self.assertFalse(release(dict(row, status="draft"), True))
        for change in [
            dict(approvedBy=""),
            dict(published=None),
            dict(published="2026-02-30"),
            dict(rightsChecked=False),
            dict(rights=""),
            dict(jurisdiction=""),
            dict(author=""),
        ]:
            with self.assertRaises(ValueError):
                release(dict(row, **change), True)

    def test_classification_and_geography(self):
        with self.assertRaises(ValueError):
            period_check(
                dict(id="fixture", period="Ancient World", year=1666), unique(read("periods"))
            )
        for lat, lon in [(20, 0), (0, 0), (91, 0), (3, 181), (1, None), (1, 2)]:
            with self.assertRaises(ValueError):
                geography(dict(id="fixture", latitude=lat, longitude=lon))
        self.assertEqual(list(duplicates(read("records"))), ["Possible duplicate: C005 and C011"])
        with self.assertRaises(ValueError):
            unique([{"id": "same"}, {"id": "same"}])

    def test_legacy_directories(self):
        for opf in Path(".").glob("*/content.opf"):
            for path in opf.parent.iterdir():
                if path.is_file():
                    for folder in ("dist", "preview"):
                        if str(path) in artwork.HOLDS:
                            self.assertFalse((Path(folder) / path).exists())
                            continue
                        output = (Path(folder) / path).read_bytes()
                        if path.suffix in (".html", ".xhtml"):
                            head, sep, body = output.partition(b"<body")
                            head, count = re.subn(b"<!--archive-seo-->.*?<!--/archive-seo-->", b"", head, flags=re.S)
                            self.assertEqual(count, 1)
                            output, menus = re.subn(b"<!--archive-menu-->.*?<!--/archive-menu-->", b"", head + sep + body, flags=re.S)
                            self.assertEqual(menus, 1)
                        if path.suffix in ('.xhtml', '.html', '.opf'):
                            entry = next(e for e in read("editions") if e["path"] == path.parent.name)
                            vector = Path(folder, "covers", entry["id"] + ".svg").read_bytes()
                            expected = artwork.transform(path.read_text(), path.parent.name, artwork.embedded_svg(vector))
                            self.assertEqual(expected.encode(), output, path)
                            if path.suffix == '.xhtml':
                                source = ET.parse(path).getroot()
                                copy = ET.fromstring(output)
                                self.assertEqual(''.join(source.itertext()),
                                                 ''.join(copy.itertext()).replace('Open full-size illustration', ''))
                        else:
                            self.assertEqual(path.read_bytes(), output, path)

    def test_quotations(self):
        c = unique(read("citations"))["diary-04"]
        verify_text(c, "my Parmazan cheese")
        with self.assertRaises(ValueError):
            verify_text(c, "my Parmesan cheese")
        with self.assertRaises(ValueError):
            verify_text(unique(read("citations"))["diary-03"], "my Parmazan cheese")

    def test_unreviewed_media_and_broken_links(self):
        with self.assertRaises(ValueError):
            validate_image(read("illustrations")[0])
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for label in [
                '<a href="missing.html">Missing</a>',
                '<a href="#absent">Missing</a>',
                '<img src="missing.jpg" alt="Missing">',
                '<img src="cover.jpg">',
            ]:
                (root / "index.html").write_text(label)
                with self.assertRaises(ValueError):
                    check_links(root)

    def test_short_read_scope(self):
        from permissions import check_reading
        grants = read("permissions")
        citations = unique(read("citations"))
        editions = unique(read("editions"))
        for name in ["preview", "dist"]:
            index = json.loads(Path(name, "pages/search.json").read_text())
            articles = [r for r in index if r["kind"] == "Article"]
            self.assertTrue(all(5 <= r["minutes"] <= 10 for r in articles))
            if name == "preview":
                covered = {k for r in articles for k in read("articles/" + r["id"])["books"]}
                self.assertEqual(covered, {r["id"] for r in index if r["kind"] == "Book"})
                self.assertEqual(len({k for r in articles for k in r["records"]}), 41)
        row = read("articles/plague-in-london")
        for key, value in [("commercial", "noncommercial"), ("source", "https://invalid.org")]:
            with self.assertRaises(ValueError):
                check_reading(row, citations, editions, {row["id"]: dict(grants[row["id"]], **{key:value})})
        with self.assertRaises(ValueError):
            check_reading(dict(row, featuredImage="unreviewed"), citations, editions, grants)
        with self.assertRaises(ValueError):
            verify_text(citations["orders-after-dark-source"], "different wording")

    def test_selection_only_release(self):
        from lxml import html
        from permissions import check_reading
        grants = read("permissions")
        citations = unique(read("citations"))
        catalogue = Path("dist/pages/search.json").read_text()
        sitemap = Path("dist/sitemap.xml").read_text()
        external = [key for key, grant in grants.items() if grant.get("gutenberg")]
        self.assertEqual(len(external), 29)
        self.assertEqual(grants["park-at-sego"]["gutenberg"], "74976")
        for key in external:
            self.assertIn("pages/" + key + ".html", catalogue)
        self.assertFalse(Path("dist/permissions.csv").exists())
        held = [key for key, grant in grants.items() if grant.get("selectionOnly")]
        self.assertEqual(len(held), 6)
        for key in held + external + ["orders-after-dark"]:
            grant = grants[key]
            self.assertIn("pages/" + key + ".html", sitemap)
            page = Path("dist/pages", key + ".html").read_text()
            doc = html.fromstring(page)
            self.assertIn(grant["source"], doc.xpath('//a/@href'))
            self.assertIn("1.E.7.", doc.get_element_by_id("source-licence").text_content())
            self.assertIn("This eBook is for the use", doc.text_content())
            self.assertNotIn("review pending", page.lower())
            if key in held:
                target = grant["edition"] + ".html"
                self.assertNotIn(target, catalogue + page + sitemap)
                self.assertFalse((Path("dist/pages") / target).exists())
        key = "orders-after-dark"
        with self.assertRaises(ValueError):
            check_reading(read("articles/" + key), citations, {},
                          {key: dict(grants[key], distribution="pending")})

    def test_search_and_seo(self):
        rows = json.loads(Path("preview/pages/search.json").read_text())
        self.assertEqual(len(rows), 78)
        for item in rows:
            page = (Path("preview") / item["url"]).read_text()
            self.assertIn("application/ld+json", page)
            self.assertIn("og:description", page)
        self.assertIn("pages/pg-4200.html", Path("dist/sitemap.xml").read_text())


class ImportTests(TestCase):
    def test_seven_epubs(self):
        # Repackage the actual supplied files as temporary EPUBs, without the
        # archive's web navigation which is outside the EPUB manifest.
        for opf in sorted(Path(".").glob("*/content.opf")):
            with self.subTest(edition=opf.parent.name), TemporaryDirectory() as tmp:
                path = Path(tmp) / "edition.epub"
                with ZipFile(path, "w") as z:
                    z.writestr(
                        "META-INF/container.xml",
                        '<container><rootfile full-path="content.opf"/></container>',
                    )
                    for f in opf.parent.iterdir():
                        if f.suffix == ".xhtml":
                            t = re.sub('<nav class="book-nav".*?</nav>', "", f.read_text())
                            z.writestr(f.name, t)
                        else:
                            z.write(f, f.name)
                row = stage(path, Path(tmp) / "staged")
                self.assertEqual(row["status"], "draft")
                self.assertTrue(row["sourceMetadata"]["title"])
                self.assertTrue(row["images"])
                self.assertEqual(len(row["chapters"]), len(ET.parse(opf).findall(".//{*}itemref")))
                for part in row["chapters"]:
                    with ZipFile(path) as z:
                        original = ET.fromstring(z.read(part["origin"])).find(".//{*}body")
                    result = ET.fromstring(part["markup"])
                    self.assertEqual(
                        compact("".join(original.itertext())), compact("".join(result.itertext()))
                    )

    def test_plain_text(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "example.txt"
            raw = "Preface\n\nCHAPTER I\nA & B.\n\nChapter II\nOne — two!\n[1] Note."
            path.write_text(raw)
            row = stage(path, Path(tmp) / "test")
            self.assertEqual(len(row["chapters"]), 3)
            self.assertEqual("".join(part["text"] for part in row["chapters"]), raw)
            self.assertFalse(release(row, True))

    def test_html_notes(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            path = folder / "test.html"
            path.write_text(
                '<title>Test</title><body><h2>Opening</h2><p>Line <em>one</em><a href="#note">1</a></p><aside id="note">Note</aside></body>'
            )
            row = stage(path, folder / "fixture")
            row.update(
                work="test",
                author="Test",
                source="https://example.org/",
                institution="Fixture",
                title="Test",
                editionDate="2000-01-01",
                completeness="supplied",
                type="Test",
                language="en",
                regions=["Test"],
                summary="Test",
                rights="fixture",
                verification="Test",
            )
            imported(row, folder / "fixture", folder)
            html = book(row)
            self.assertIn("<em>one</em>", html)
            self.assertIn('href="#part-1-note"', html)
            self.assertIn('id="part-1-note"', html)
            self.assertIn('href="#part-1-heading-0"', html)

    def test_rejected_input(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.html"
            for i, bad in enumerate(
                (
                    '<a href="missing.html">test</a>',
                    '<img src="../file.png">',
                    "<script>test()</script>",
                )
            ):
                path.write_text("<body>" + bad + "</body>")
                with self.assertRaises(ValueError):
                    stage(path, Path(tmp) / str(i))


if __name__ == "__main__":
    main(verbosity=2)
