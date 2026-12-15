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
        self.assertIn("The sea!",p.inner_text("blockquote.selection"))
        p.get_by_text("Read the source passage",exact=False).click()
        p.wait_for_url("**/pg-1170.html#part-4")
        p.locator("#part-4 nav a").get_by_text("Next part").first.click()
        p.wait_for_url("**#part-5")
        p.locator("#part-5 nav a").get_by_text("Back to contents").first.click()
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
