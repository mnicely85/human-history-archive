"""Reader-first preview tests against approved content only."""
from pathlib import Path
import json
import os
import unittest

from lxml import html
from interactions import BrowserCase


class FirstLook(BrowserCase):
    def test_one_tap(self):
        for width in (320, 375, 390, 430, 1280):
            with self.subTest(width=width):
                p = self.open_site(width)
                p.goto(self.base)
                lead = p.locator(".lead-story")
                self.assertIn("Born a freeman", lead.inner_text())
                self.assertLess(lead.bounding_box()['y'] + lead.bounding_box()['height'], 568)
                lead.tap() if width < 800 else lead.click()
                p.wait_for_url("**/pages/born-a-freeman.html")
                self.assertIn("Solomon Northup", p.inner_text('.story-author'))
                self.assertIn("1853", p.inner_text('.story-author'))
                opening = p.locator(".selection p").first
                self.assertTrue(opening.inner_text().startswith("Having been born a freeman"))
                self.assertLess(opening.bounding_box()['y'] + 32, p.locator('#readingBar').bounding_box()['y'])
                self.assertTrue(p.locator('.licence-opening').is_visible())
                p.click('.licence-opening summary')
                self.assertFalse(p.locator('.licence-opening p').is_visible())
                self.assertTrue(opening.is_visible())
                p.click('.licence-opening summary')
                p.click('.licence-opening a[href="#source-licence"]')
                self.assertTrue(p.locator('#source-licence[open] div').is_visible())
                p.click('.next-reading a:first-child')
                p.wait_for_url("**/pg-45631.html#part-2")
                self.assertIn("Twelve Years a Slave", p.inner_text("h1"))
                p.go_back()
                p.click('.next-reading a[href="learning-to-read.html"]')
                p.wait_for_url("**/learning-to-read.html")
                p.click('.next-reading a:first-child')
                p.wait_for_selector('.book-nav')
                self.assertIn('/douglass/', p.url)
                self.assertTrue(p.locator('.book-nav').is_visible())

    def test_explore_search(self):
        for width in (320, 390, 1280):
            p = self.open_site(width)
            p.goto(self.base + "pages/books.html")
            p.click('#exploreMenu summary')
            p.keyboard.press('Escape')
            self.assertFalse(p.locator('#exploreMenu').evaluate('m=>m.open'))
            p.click('#exploreMenu summary')
            p.click('#exploreMenu a[href$="#archive"]')
            p.fill('#q','Roman')
            p.press('#q','Enter')
            self.assertEqual(p.locator('#cards .card').count(), 5)
            self.assertTrue(p.locator('#results').evaluate('r=>r===document.activeElement'))
            p.wait_for_function('document.getElementById("results").getBoundingClientRect().top < 180')
            self.assertGreaterEqual(p.locator('#results').bounding_box()['y'], 0)

    def test_synopses(self):
        for width in (320, 390, 1280):
            p = self.open_site(width)
            p.goto(self.base + "pages/books.html")
            blurbs = p.locator(".shelf-edition .shelf-synopsis")
            self.assertEqual(blurbs.count(), 23)
            self.assertEqual(len(set(blurbs.all_inner_texts())), 23)
            self.assertTrue(blurbs.evaluate_all("""nodes => nodes.every(n =>
                n.innerText.trim() && n.scrollHeight <= 3 * parseFloat(getComputedStyle(n).lineHeight) + 1
                && n.scrollWidth <= n.clientWidth)"""), width)

    def test_daily(self):
        p = self.page
        p.goto(self.base)
        p.evaluate("""() => {
          const Original = Date;
          window.Date = class extends Original {
            constructor(...args){ super(...(args.length ? args : [2026, 0, 1])) }
          };
          events.forEach(e=>e[1]='09-02');
          daily();
        }""")
        self.assertFalse('No verified anniversary' in p.inner_text('#daily'))
        href = p.get_attribute('#dailyContent a','href')
        self.assertNotEqual(href,p.get_attribute('.lead-story','href'))
        self.assertIn('min read',p.inner_text('#dailyContent'))
        p.evaluate("events[0][1]='01-01'; daily()")
        self.assertTrue(p.locator('#dailyContent [data-event-id]').is_visible())

    def test_sources_text_and_navigation(self):
        root = Path(os.getenv("TEST_SITE", "dist"))
        for path in root.rglob('*'):
            if path.suffix not in ('.html','.xhtml'):
                continue
            doc = html.fromstring(path.read_bytes(), parser=html.HTMLParser(encoding="utf-8"))
            nav = doc.get_element_by_id('mainNav')
            self.assertEqual(nav.xpath('./a/text()|./details/summary/text()'),
                             ['Short Reads','Books','Explore','My Shelf'],path)
            self.assertEqual(len(nav.xpath('./details/div/a')),7)
        for source in list(Path('content/articles').glob('*.json')) + list(Path('content/documents').glob('*.json')):
            entry = json.loads(source.read_text())
            if entry['status'] != 'approved':
                continue
            doc = html.fromstring((root/'pages'/source.with_suffix('.html').name).read_text())
            onward = doc.xpath('//nav[@class="next-reading"]/a/@href')
            self.assertTrue(onward and not onward[0].startswith('http'))
            self.assertIn('Read another account',doc.xpath('//nav[@class="next-reading"]')[0].text_content())
            self.assertTrue(doc.xpath('//a[@href="#reading-sources"]'))
            if entry.get('format') == 'first-person':
                self.assertTrue(doc.xpath('//nav[@class="next-reading"]/a[small and contains(.,"Read another account")]'), source)
                if entry['books']:
                    self.assertTrue(doc.xpath('//nav[@class="next-reading"]/a[contains(.,"Continue in the book")]'), source)
            if entry['id'] != 'chesney-crossing':
                self.assertIn('1.E.7.', doc.get_element_by_id('source-licence').text_content())
                notice, = doc.xpath('//p[a[@href="#source-licence"]]')
                wording = ' '.join(notice.text_content().split()).removesuffix(' Full licence')
                terms = ' '.join(doc.get_element_by_id('source-licence').text_content().split())
                self.assertTrue(wording.startswith('This eBook is for the use'), source)
                self.assertIn(wording, terms, source)
                if entry.get('format') == 'first-person':
                    self.assertTrue(notice.xpath('parent::details[@open]/following-sibling::blockquote[@class="selection"]'), source)
                    self.assertFalse(notice.xpath('parent::details/preceding-sibling::blockquote'), source)
            if entry.get('format') == 'first-person':
                text = [para for sec in entry['sections'] for group in sec['passages'] for para in group]
                paragraphs = doc.xpath('//blockquote[@class="selection"]//p')
                # Plain-text Gutenberg files use underscores to mark emphasis.
                for em in doc.xpath('//blockquote[@class="selection"]//em'):
                    em.text = "_" + em.text + "_"
                self.assertEqual([p.text_content() for p in paragraphs], text, source)


if __name__ == '__main__':
    unittest.main(verbosity=2)
