"""Cross-format reading journeys in the private preview."""
import os
import unittest
from interactions import BrowserCase


class Reader(BrowserCase):
    def test_preferences_and_resume(self):
        p = self.open_site(390)
        p.goto(self.base + "pages/fire-and-household.html")
        p.get_by_role("button", name="Reading options").click()
        for label in ("Light", "Parchment", "Dark", "Larger", "Loose", "Wide"):
            p.get_by_role("button", name=label, exact=True).click()
        p.keyboard.press("Escape")
        p.evaluate("scrollTo(0,2500)")
        p.wait_for_timeout(300)
        p.locator("#readingBar").get_by_text("Bookmark").click()
        p.locator("#readingBar").get_by_text("Save").click()
        p.goto(self.base + "pages/shelf.html")
        p.reload()
        self.assertEqual(p.locator("#shelf a").count(), 3)
        p.locator("#shelf a").last.click()
        p.wait_for_function("Math.abs(scrollY-2500)<10")
        self.assertEqual(p.locator("html").get_attribute("data-paper"), "dark")
        p.goto(self.base + "pages/pg-23.html")
        p.locator('a[href*="-4.htm.xhtml"]').first.click()
        p.wait_for_selector(".book-nav")
        self.assertEqual(p.evaluate("getComputedStyle(document.body).fontSize"), "20px")
        self.assertEqual(p.evaluate("getComputedStyle(document.body).maxWidth"), "928px")
        self.assertEqual(p.evaluate("getComputedStyle(document.body).lineHeight"), "40px")
        p.locator(".book-nav [rel=next]").click()
        p.wait_for_url("**/*-5.htm.xhtml")
        p.evaluate("scrollTo(0,1800)")
        p.wait_for_timeout(300)
        p.goto(self.base)
        p.locator("#continue a").last.click()
        p.wait_for_function("Math.abs(scrollY-1800)<10")

    def test_imports_and_anniversaries(self):
        p = self.page
        self.assertEqual(p.evaluate("events.length"),77)
        self.assertEqual(p.evaluate("new Set(events.map(x=>x[1]).filter(Boolean)).size"),30)
        p.goto(self.base+"#event-equiano-1")
        p.locator("#eventPreview a[href*=equiano]").first.click()
        p.wait_for_selector(".book-nav")
        p.goto(self.base+"pages/the-sea.html")
        self.assertIn("The sea!", " ".join(p.locator("blockquote.selection").all_inner_texts()))
        p.get_by_text("Read the source passage",exact=False).click()
        p.wait_for_url("**/pg-1170.html#part-4")
        p.locator("#part-4 nav a").get_by_text("Next part").first.click()
        p.wait_for_url("**#part-5")
        p.locator("#part-5 nav a").get_by_text("Back to contents").first.click()
        p.wait_for_url("**#contents")

    def test_pepys_notes(self):
        for width in (320, 390, 1280, 1920):
            with self.subTest(width=width):
                p = self.open_site(width)
                p.goto(self.base + "pepys/7333808663684546093_4200-h-27.htm.xhtml")
                self.assertEqual(p.locator(".diary-date").first.inner_text().strip(), "September 1st.")
                self.assertNotIn("Sir Thomas Bludworth. See June", p.inner_text("body"))
                marker = p.get_by_role("button", name="Read editorial note 1", exact=True)
                marker.focus()
                before = p.evaluate("scrollY")
                p.keyboard.press("Enter")
                self.assertIn("Sir Thomas Bludworth.", p.inner_text("#diaryNote"))
                self.assertTrue(p.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                p.keyboard.press("Escape")
                self.assertTrue(marker.evaluate("m => m === document.activeElement"))
                self.assertAlmostEqual(p.evaluate("scrollY"), before, delta=2)
                marker.click()
                p.click("#diaryNote button")
                self.assertFalse(p.locator("#diaryNote").is_visible())
                if width >= 1280:
                    self.assertLess(p.locator(".diary-entry").first.bounding_box()["width"], 720)

    def test_preserved_pepys(self):
        from pathlib import Path
        import xml.etree.ElementTree as ET
        p = self.page
        count = 0
        for path in sorted(Path("pepys").glob("*.htm.xhtml")):
            with self.subTest(path=path):
                p.goto(self.base + str(path))
                body = ET.parse(path).find(".//{*}body")
                source = "".join(body.itertext())
                # Recombine notes and diary in place, ignoring only layout whitespace and reader UI.
                rendered = p.evaluate("""() => {
                    const body = document.body.cloneNode(true);
                    body.querySelectorAll('.archive-mast,.archive-licence,.partInfo,#readingBar,#preferences,#diaryNote,.diary-note button')
                        .forEach(n => n.remove());
                    return body.textContent;
                }""")
                self.assertTrue("".join(source.split()) == "".join(rendered.split()))
                count += p.locator(".diary-note button").count()
                if path.name.endswith("-5.htm.xhtml"):
                    self.assertIn("the first time that ever I saw the sport.", p.inner_text("body"))
                    self.assertNotIn("The game was originally played", p.inner_text("body"))
                if path.name.endswith("-0.htm.xhtml"):
                    self.assertIn("Fifth-monarchy-men [will] stick", p.inner_text("body"))
                if path.name.endswith("-18.htm.xhtml"):
                    self.assertNotIn("a slip of paper inserted in the Diary", p.inner_text("body"))
                if path.name.endswith("-29.htm.xhtml"):
                    self.assertIn("[Sir] W. Pen to White Hall", p.inner_text("body"))
        self.assertEqual(count, 1009)

    def test_chesney_scan(self):
        for width in (320, 390, 1280, 1920):
            with self.subTest(width=width):
                p = self.open_site(width)
                p.goto(self.base + "pages/chesney-1921.html")
                self.assertEqual(p.locator(".scan").count(), 182)
                p.locator(".scanLinks a").first.click()
                p.wait_for_url("**#part-5")
                self.assertEqual(p.locator(".page-ref").count(), 56)
                self.assertIn("I was born in the townland", p.inner_text(".journal-text"))
                self.assertTrue(p.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                self.assertEqual(p.locator(".reading-break").count(), 90)
                toggle = p.locator(".break-choice input")
                toggle.uncheck()
                self.assertFalse(p.locator(".reading-break").first.is_visible())
                toggle.check()
                self.assertTrue(p.locator(".reading-break").first.is_visible())
                if width >= 1280:
                    column = p.locator(".journal-text").bounding_box()
                    self.assertLess(column["width"], 720)
                    self.assertLess(p.locator("#journal-1").bounding_box()["x"], column["x"])
                p.click(".journal-pages summary")
                p.click('.journal-pages a[href="#journal-28"]')
                p.wait_for_url("**#journal-28")
                p.click("#journal-28")
                p.wait_for_url("**#scan-48")
                p.click('#scan-48 a[href="#journal-28"]')
                p.wait_for_url("**#journal-28")
                p.click("#journal-1")
                p.wait_for_url("**#scan-21")
                p.wait_for_function("document.querySelector('#scan-21 img').naturalWidth > 0")
                p.click("#scan-21 summary")
                self.assertIn("I was born", p.inner_text("#scan-21 details"))
                self.assertTrue(p.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                p.goto(self.base + "pages/chesney-1921.html#scan-186")
                p.wait_for_function("document.querySelector('#scan-186 img').naturalWidth > 0")
                self.assertIn("Page 166", p.inner_text("#scan-186"))

    def test_four_readings(self):
        for width in (390, 1440):
            p = self.open_site(width)
            for number in (41218, 8901, 4361, 57306):
                with self.subTest(width=width, edition=number):
                    p.goto(self.base + "pages/new-readings.html")
                    p.click(f'a[href="pg-{number}.html"]')
                    sample = p.locator('.volume-links a[href$=".html"]')
                    self.assertRegex(sample.inner_text(), r"^[5-9]-minute excerpt$")
                    sample.click()
                    p.wait_for_selector("blockquote.selection")
                    if number in (4361, 57306):
                        self.assertFalse(p.locator(".edition-portrait img").count())
                        p.click(".edition-portrait a")
                        p.wait_for_function("document.querySelector('img:target')?.naturalWidth > 0")
                        p.go_back()
                        p.wait_for_selector("blockquote.selection")
                    p.get_by_text("Read the source passage", exact=False).click()
                    p.wait_for_url(f"**#sample-{number}")
                    p.wait_for_function("Math.abs(document.querySelector(':target').getBoundingClientRect().y)<48")
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                    p.click('.volume-links a[href="#contents"]')
                    p.wait_for_url("**#contents")

    def test_unavailable_storage(self):
        p=self.page
        p.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw Error('blocked')}})")
        p.goto(self.base+'pages/pepys-to-coventry.html')
        p.get_by_role('button',name='Reading options').click()
        self.assertIn("unavailable",p.inner_text("#storageNote"))
        p.get_by_text("Dark",exact=True).click()
        self.assertEqual(p.locator("html").get_attribute("data-paper"),"dark")


if __name__=="__main__":
    os.environ["TEST_SITE"]="preview"
    unittest.main(verbosity=2)
