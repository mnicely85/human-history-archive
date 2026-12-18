"""Check the published URL inventory, crawlability and Netlify deploy boundaries."""
import json
import os
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.parse import urljoin

from lxml import html

sys.path.insert(0, str(Path("tools").resolve()))
from build import assemble
from seo import public_build

BASE = "https://humanhistoryarchive.com/"
OLD = "profound-fudge-383fc8.netlify.app"


def pages(root):
    for path in root.rglob("*"):
        if path.suffix in (".html", ".xhtml"):
            yield path, html.fromstring(path.read_bytes(), parser=html.HTMLParser(encoding="utf-8"))


class Domain(unittest.TestCase):
    def test_sitemap_and_metadata(self):
        root = Path("dist")
        locs = ET.parse(root / "sitemap.xml").findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")
        urls = {node.text for node in locs}
        self.assertEqual(len(urls), len(locs))
        self.assertIn(BASE, urls)
        indexed, links = set(), {}
        for path, doc in pages(root):
            url = BASE + ("" if path == root / "index.html" else path.relative_to(root).as_posix())
            links[url] = {urljoin(url, href).split("#")[0] for href in doc.xpath("//a/@href")}
            canonical = doc.xpath('//link[@rel="canonical"]/@href')
            if doc.xpath('//meta[@name="robots" and contains(@content,"noindex")]'):
                self.assertFalse(canonical)
                self.assertNotIn(url, urls)
                continue
            self.assertEqual(len(canonical), 1, path)
            self.assertIn(canonical[0], urls)
            if path.name == "index.html" and path.parent != root:
                self.assertTrue(canonical[0].startswith(BASE+"pages/pg-"))
                continue
            self.assertEqual(canonical, [url])
            indexed.add(url)
            self.assertNotIn(OLD, path.read_text())
            self.assertEqual(doc.xpath('//meta[@property="og:url"]/@content'), [url])
            for prop in ("title", "description"):
                value = doc.xpath(f'//meta[@property="og:{prop}"]/@content')
                self.assertTrue(len(value) == 1 and value[0].strip(), path)
                self.assertEqual(value, doc.xpath(f'//meta[@name="twitter:{prop}"]/@content'))
            data, = doc.xpath('//script[@type="application/ld+json"]/text()')
            schema = json.loads(data)
            self.assertEqual(schema["url"], url)
            self.assertEqual(schema["@context"], "https://schema.org")
            self.assertTrue(doc.xpath("//title/text()"))
            self.assertEqual(len(doc.xpath('//meta[@name="description"]')), 1)
        self.assertEqual(indexed, urls)
        seen = {BASE}
        while True:
            more = {v for k in seen for v in links.get(k, ()) if v in links} - seen
            if not more:
                break
            seen.update(more)
        self.assertFalse(urls - seen, urls - seen)
        for item in json.loads((root / "pages/search.json").read_text()):
            self.assertIn(BASE + item["url"], urls)
        self.assertNotIn(BASE+"pages/shelf.html", urls)

    def test_redirects_and_robots(self):
        self.assertEqual(Path("dist/robots.txt").read_text().splitlines(),
                         ["User-agent: *", "Allow: /", "Sitemap: "+BASE+"sitemap.xml"])
        self.assertEqual(Path("dist/_redirects").read_text().splitlines(),
                         [f"{scheme}://{OLD}/* {BASE}:splat 301!" for scheme in ("https","http")])

    def check_private(self, root):
        self.assertFalse((root/"sitemap.xml").exists())
        self.assertFalse((root/"_redirects").exists())
        self.assertNotIn("Sitemap:", (root/"robots.txt").read_text())
        self.assertIn("X-Robots-Tag: noindex", (root/"_headers").read_text())
        for path, doc in pages(root):
            self.assertTrue(doc.xpath('//meta[@name="robots" and contains(@content,"noindex")]'), path)
            self.assertFalse(doc.xpath('//link[@rel="canonical"]'), path)

    def test_preview(self):
        self.check_private(Path("preview"))

    def test_netlify_contexts(self):
        for context in ("branch-deploy", "deploy-preview", "dev"):
            with patch.dict(os.environ, CONTEXT=context):
                self.assertFalse(public_build(False))
        with patch.dict(os.environ, CONTEXT="production"):
            self.assertFalse(public_build(True))
            self.assertTrue(public_build(False))
        with TemporaryDirectory() as directory, patch.dict(os.environ, CONTEXT="deploy-preview"):
            root = Path(directory)
            counts = assemble(root, False)
            self.assertEqual(counts["articles"], 49)
            self.check_private(root)


if __name__ == "__main__":
    unittest.main(verbosity=2)
