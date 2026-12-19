"""Browser journeys for published readings and the editorial preview."""

import os
import unittest
from pathlib import Path

from interactions import BrowserCase


class Discovery(BrowserCase):
    def test_mobile_reading(self):
        for width in (320, 375, 390, 768, 1280):
            with self.subTest(width=width):
                p = self.open_site(width)
                p.get_by_role("link", name="Short Reads", exact=True).first.click()
                p.wait_for_url("**/pages/articles.html")
                p.click('.teaser a[href="fire-and-household.html"]')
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

    def test_short_reads_by_era(self):
        for width in (390, 1280):
            p = self.open_site(width)
            if width < 800:
                p.tap("#filterToggle")
            p.select_option("#period", label="Early Modern World")
            p.click("#eraReads")
            p.wait_for_url("**/articles.html?era=*")
            self.assertEqual(p.locator('[name=era]').input_value(), "Early Modern World")
            self.assertGreaterEqual(p.locator(".teaser:visible").count(), 2)
            p.select_option('[name=time]', "5-7")
            p.fill('[name=q]', "great fire")
            p.press('[name=q]', 'Enter')
            p.reload()
            self.assertEqual(p.locator(".teaser:visible").count(), 2)
            p.click('.teaser a[href="fire-and-household.html"]')
            p.go_back()
            self.assertEqual(p.locator('[name=q]').input_value(), "great fire")
            p.select_option('[name=time]', "8-10")
            self.assertIn("No readings", p.inner_text(".sr-count"))
            p.click('button[type=reset]')
            self.assertGreaterEqual(p.locator(".teaser:visible").count(), 5)
            self.assertEqual(p.locator('[name=era]').input_value(), "")
            p.goto(self.base)
            p.click("#mainNav a:first-child")
            p.wait_for_url("**/pages/articles.html")

    def test_era_jumps_and_letter(self):
        p = self.open_site(390)
        p.goto(self.base + "#library")
        self.assertEqual(p.locator('a[href$="documents.html"]').count(), 0)
        p.fill("#librarySearch", "Coventry")
        p.click('#readingLibrary a[href$="pepys-to-coventry.html"]')
        p.wait_for_selector(".transcript")
        p.go_back()
        p.click('#bookShelf a[href$="#eras"]')
        p.wait_for_selector("#eras[open]")
        self.assertEqual(p.locator(".era-jumps a:visible").count(), 7)
        p.click('.era-jumps a[href="#era-world-war-i"]')
        p.wait_for_selector("#era-world-war-i:target")
        self.assertEqual(p.locator("#era-world-war-i .teaser").count(), 11)
        p.click("#era-world-war-i .era-title a")
        p.wait_for_selector("#eras[open]")
        p.fill('[name=q]', "Endurance")
        self.assertEqual(p.locator(".era-group:visible").count(), 1)
        self.assertEqual(p.locator(".era-jumps a:visible").count(), 1)
        p.goto(self.base + "pages/documents.html")
        self.assertTrue(p.locator('a[href="pepys-to-coventry.html"]').is_visible())

    def test_source_access(self):
        for width in (320, 390, 1280):
            p = self.open_site(width)
            for name in ("fire-and-household", "pepys-to-coventry"):
                with self.subTest(width=width, name=name):
                    p.goto(self.base + f"pages/{name}.html")
                    p.get_by_text("Sources and licence", exact=True).click()
                    self.assertTrue(p.url.endswith("#reading-sources"))
                    p.locator(".source-notice summary").click()
                    self.assertTrue(p.locator(".source-notice details div").is_visible())
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                    p.get_by_role("link", name="Full Project Gutenberg License").click()
                    p.wait_for_selector("#pg-footer-heading:target")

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
        pages = Path(os.environ.get("TEST_SITE", "dist")) / "pages"
        for path in sorted(pages.glob("*.html")):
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
            p.wait_for_url("**#text")


if __name__ == "__main__":
    os.environ.setdefault("TEST_SITE", "preview")
    unittest.main(verbosity=2)
