"""Browser journeys unique to the editorial preview."""

import os
import unittest
from pathlib import Path

from interactions import BrowserCase


class Discovery(BrowserCase):
    def test_mobile_reading(self):
        for width in (320, 375, 390, 768, 1280):
            with self.subTest(width=width):
                p = self.open_site(width)
                if width < 800:
                    p.tap("#navToggle")
                p.get_by_role("link", name="Articles", exact=True).first.click()
                p.wait_for_url("**/pages/articles.html")
                p.click(".teaser a")
                p.wait_for_url("**/pages/fire-and-household.html")
                self.assertEqual(p.locator("blockquote.selection").count(), 8)
                self.assertIn("my Parmazan cheese", p.inner_text("article"))
                self.assertIn("6 min read", p.inner_text("article"))
                self.assertEqual(p.locator("h1").count(), 1)
                self.assertTrue(p.locator("meta[name=description]").get_attribute("content"))
                p.click('a[href="pepys-to-coventry.html"]')
                p.wait_for_url("**/pages/pepys-to-coventry.html")
                self.assertIn("SIR, The fire", p.inner_text(".transcript"))
                p.click('a[href="pg-4200.html"]')
                p.wait_for_url("**/pages/pg-4200.html")
                p.click('a[href$="#pgepubid00086"]')
                self.assertEqual(p.inner_text(":target").strip(), "SEPTEMBER 1666")

    def test_discovery(self):
        p = self.page
        p.fill("#q", "great fire")
        self.assertTrue(
            p.locator('#relatedResults a[href$="fire-and-household.html"]').is_visible()
        )
        p.click('#relatedResults a[href$="fire-and-household.html"]')
        p.click('a[href$="#event-e004"]')
        p.wait_for_selector('#eventPreview a[href$="fire-and-household.html"]')
        self.assertIn("Great Fire", p.inner_text("#eventPreview"))
        p.click('#eventPreview a[href$="fire-and-household.html"]')
        p.click('a[href$="#place-e004"]')
        p.wait_for_selector('#mapPreview a[href$="fire-and-household.html"]')
        self.assertIn("London", p.inner_text("#mapPreview"))

    def test_static_accessibility(self):
        p = self.page
        for path in sorted(Path("preview/pages").glob("*.html")):
            p.goto(self.base + "pages/" + path.name)
            self.assertTrue(p.title())
            self.assertEqual(p.locator("main h1").count(), 1)
            self.assertEqual(p.locator("img:not([alt])").count(), 0)
            self.assertTrue(
                p.evaluate(
                    """() => [...document.links].every(a=>a.innerText.trim()||a.ariaLabel)"""
                )
            )
            p.keyboard.press("Tab")
            self.assertEqual(p.evaluate("document.activeElement.className"), "skip")
            p.keyboard.press("Enter")
            self.assertTrue(p.url.endswith("#text"))


if __name__ == "__main__":
    os.environ["TEST_SITE"] = "preview"
    unittest.main(verbosity=2)
