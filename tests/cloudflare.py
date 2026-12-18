"""Check Cloudflare staging and production builds without deploying either."""
import os
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path("tools").resolve()))
from build import assemble
from cloudflare import build_cloudflare
from domain import pages


class Cloudflare(unittest.TestCase):
    def test_build_modes(self):
        with TemporaryDirectory() as directory, patch.dict(os.environ, CONTEXT="production"):
            root = Path(directory)
            original = root / "original"
            original.mkdir()
            assemble(original, preview=False)
            with patch("cloudflare.ROOT", root):
                build_cloudflare(production=True)
                site = root / "cloudflare-dist"
                for path in original.rglob("*"):
                    if path.is_file() and path.name != "_redirects":
                        self.assertEqual(path.read_bytes(), (site / path.relative_to(original)).read_bytes(), path)
                self.assertEqual((site / "_headers").read_text().splitlines(), [
                    "https://human-history-archive.dnicely85.workers.dev/*",
                    "  X-Robots-Tag: noindex, nofollow",
                ])
                self.assertIn("https://humanhistoryarchive.com/sitemap.xml",
                              (site / "robots.txt").read_text())
                build_cloudflare()
                self.assertFalse((site / "sitemap.xml").exists())
                self.assertIn("noindex", (site / "_headers").read_text())
                self.assertEqual({p.relative_to(site) for p, _ in pages(site)},
                                 {p.relative_to(original) for p, _ in pages(original)})
                for path, doc in pages(site):
                    self.assertTrue(doc.xpath('//meta[@name="robots" and contains(@content,"noindex")]'), path)
                rewrites = (site / "_redirects").read_text().splitlines()
                self.assertIn("/ /index.html 200", rewrites)
                self.assertIn("/pepys/ /pepys/index.html 200", rewrites)
                self.assertNotIn("netlify.app", str(rewrites))
                self.assertTrue((site / "pages/pg-45631.html").is_file())
                self.assertFalse((site / "pages/northup-frontispiece.jpg").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
