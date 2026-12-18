"""Release checks for the illustrated library and source-only records."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET

from lxml import html
from interactions import BrowserCase

sys.path.insert(0, str(Path("tools").resolve()))
from artwork import COVERS, HOLDS, HOTEL, check_assets, redirects
from covers import DESIGNS
from image_register import NORTHUP, rows

SITE = Path('dist')


class Artwork(unittest.TestCase):
    def test_evidence(self):
        entries = list(rows(SITE))
        self.assertEqual(Counter(r[0] for r in entries),
                         {'In edition':371, 'Withheld':384, 'Archive cover':23})
        self.assertEqual(len({r[7] for r in entries if r[0]=='Withheld'}), 381)
        northup = [r for r in entries if r[1] == 'pg-45631' and r[0] != 'Archive cover']
        self.assertEqual({r[6].split('_')[-1] for r in northup}, set(NORTHUP['parts']))
        self.assertTrue(all(r[0]=='Withheld' for r in northup))
        portrait = Path('content/images/northup-frontispiece.jpg')
        self.assertIn(hashlib.sha256(portrait.read_bytes()).hexdigest(), [r[7] for r in northup])
        for name in ('rights', 'permissions.csv', 'phase2-images.csv', 'phase2-images.html', 'phase2-permissions.csv'):
            self.assertFalse((SITE / name).exists())

    def test_reject_unverified_files(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('unexpected.jpg', 'seacole/3067516574683428888_seacole01.png',
                         'covers/pg-23.svg'):
                path = root / name
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(b'changed')
                with self.assertRaises(ValueError):
                    check_assets(root, {'covers/pg-23.svg':b'expected'})
                path.unlink()

    def test_replacements(self):
        self.assertEqual(len(COVERS), 6)
        rules = redirects().splitlines()
        self.assertEqual(len(rules), 19)
        for rule in rules:
            old, new, code = rule.split()
            self.assertIn(old[1:], HOLDS)
            self.assertEqual(code, '302')
            self.assertTrue((SITE / new[1:].split('#')[0]).is_file())
        for folder in ('dist', 'preview'):
            site = Path(folder)
            self.assertTrue(all(not (site / f).exists() for f in HOLDS))
            self.assertEqual({p.stem for p in (site / 'covers').glob('*.svg')}, {key for key in DESIGNS if (site / "pages" / (key + ".html")).exists()})
            books = [b for b in json.loads((site / "pages/search.json").read_text()) if b["kind"] == "Book"]
            shelf = html.parse(str(site / "pages/books.html"))
            self.assertEqual(set(shelf.xpath('//a[@class="shelf-edition"][img]/@href')),
                             {b["id"] + ".html" for b in books})
            for opf in site.glob('*/content.opf'):
                for item in ET.parse(opf).findall('.//{*}item'):
                    self.assertTrue((opf.parent / item.get('href')).is_file())
            plates = []
            for page in [*site.glob('grant/*.xhtml'), site/'pages/pg-4361.html']:
                plates += html.parse(str(page)).xpath('//span[@class="open-plate"]')
            self.assertEqual(len(plates), 52)
            for item in plates:
                a = item.getparent()
                self.assertEqual(a.tag, 'a')
                self.assertTrue(a.get('href'))
                self.assertIsNone(a.get('aria-label'))
                self.assertIn("Open full-size illustration", a.text_content())
            for page in [site/'seacole/index.html', *site.glob('seacole/*-0.htm.xhtml')]:
                doc = html.parse(str(page), parser=html.HTMLParser(encoding='utf-8'))
                self.assertEqual(doc.xpath('//img[contains(@src,"seacole01.png")]/@alt'), [HOTEL])

    def test_licences(self):
        for book in json.loads(Path('content/editions.json').read_text()):
            source = ET.parse(book['licensePath'])
            notice = ' '.join(''.join(source.find('.//{*}footer/{*}blockquote').itertext()).split())
            path = SITE/book['path']
            for page in [path/'index.html', *path.glob('*.xhtml'), SITE/'pages'/(book['id']+'.html')]:
                doc = html.parse(str(page), parser=html.HTMLParser(encoding='utf-8'))
                box, = doc.xpath('//*[@class="archive-licence"]')
                self.assertIn(notice, box.text_content())
                self.assertIn(book['source'], box.xpath('.//a/@href'))
                self.assertTrue(box.xpath('.//a[contains(@href,"#")]/@href'))


class Library(BrowserCase):
    def test_masthead_and_bindings_without_extra_requests(self):
        for width in (320, 393, 1280):
            p = self.open_site(width)
            for resource in ('**/navigation.css', '**/covers/*.svg', '**/archive-icon.svg'):
                p.route(resource, lambda route: route.abort())
            p.goto(self.base)
            mast = p.locator('.archive-mast')
            self.assertEqual(mast.evaluate('m=>getComputedStyle(m).backgroundColor'), 'rgb(23, 45, 59)')
            self.assertTrue(p.locator('#mainNav').evaluate("""nav=>{
                const labels = [...nav.children].map(el=>el.getBoundingClientRect());
                return labels.length===4 && labels.every((r,i)=>r.top===labels[0].top
                    && r.left>=0 && r.right<=innerWidth && (!i || r.left>=labels[i-1].right));
            }"""))
            p.click('#exploreMenu summary')
            self.assertTrue(p.locator('#exploreMenu a[href="#archive"]').is_visible())
            p.keyboard.press('Escape')
            p.click('#mainNav a[href$="books.html"]')
            self.assertEqual(p.locator('.shelf-edition img').count(), 23)
            self.assertTrue(p.evaluate("""[...document.querySelectorAll('.shelf-edition img')].every(i=>
                i.complete && i.naturalWidth===480 && i.naturalHeight===720)"""))
            p.locator('.shelf-edition[href="pg-8901.html"]').click()
            p.wait_for_function("document.querySelector('.binding img')?.naturalWidth===480")
            self.assertIn('Byron', p.inner_text('h1'))

    def test_shelf(self):
        for width in (320, 390, 1280):
            p = self.open_site(width)
            p.goto(self.base + 'pages/books.html')
            self.assertEqual(p.locator('.shelf-edition').count(), 23)
            self.assertTrue(p.evaluate('[...document.querySelectorAll(".shelf-edition img")].every(i=>i.naturalWidth===480)'))
            p.locator('.shelf-edition[href="pg-23031.html"]').press('Enter')
            p.wait_for_selector('.binding img')
            self.assertIn('Seacole', p.inner_text('h1'))
            self.assertTrue(p.evaluate('document.documentElement.scrollWidth <= innerWidth'))

    def test_source_routes(self):
        p = self.open_site(390)
        p.goto(self.base + '#read-E010')
        p.wait_for_selector('#readingText')
        self.assertIn('withheld', p.inner_text('#readingText'))
        p.goto(self.base + '#read-X005')
        p.click('#reader a[href$="#source-licence"]')
        p.wait_for_selector('#source-licence[open]')
        self.assertIn('1.E.7.', p.inner_text('#source-licence'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
