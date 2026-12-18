"""Build the approved Cloudflare site. Keep the workers.dev address out of search."""
import argparse
import os
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from artwork import redirects
from build import assemble
from validate import ROOT, require


def build_cloudflare(production=False):
    target = ROOT / "cloudflare-dist"
    # The editorial --preview switch is deliberately unavailable here.
    os.environ["CONTEXT"] = "production" if production else "deploy-preview"
    with TemporaryDirectory(dir=ROOT) as temp:
        output = Path(temp)
        counts = assemble(output, preview=False)
        if production:
            # Cloudflare applies this rule only on the public test hostname.
            require((output / "sitemap.xml").is_file(), "Missing production sitemap")
            (output / "_headers").write_text(
                "https://human-history-archive.dnicely85.workers.dev/*\n"
                "  X-Robots-Tag: noindex, nofollow\n"
            )
        else:
            require("X-Robots-Tag: noindex" in (output / "_headers").read_text(),
                    "Cloudflare trial needs a noindex header")
            require(not (output / "sitemap.xml").exists(), "Unexpected trial sitemap")
        # With automatic HTML redirects disabled, preserve both / and /index.html.
        # The old netlify.app host's 301s must stay on Netlify.
        indexes = sorted(p.relative_to(output).as_posix() for p in output.rglob("index.html"))
        (output / "_redirects").write_text("".join(
            f"/{name[:-len('index.html')]} /{name} 200\n" for name in indexes
        ) + redirects())
        assets = [p for p in output.rglob("*") if p.is_file()]
        require(len(assets) <= 20000, "Cloudflare Free file count exceeded")
        for asset in assets:
            require(asset.stat().st_size <= 25 * 1024**2, f"Cloudflare file too large: {asset.name}")
        if target.exists():
            require((target / "pages/data.js").is_file(), "Unexpected Cloudflare output directory")
            shutil.rmtree(target)
        output.rename(target)
    print("Cloudflare", os.environ["CONTEXT"], counts)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--production", action="store_true", help="Generate indexable custom-domain metadata")
    build_cloudflare(cli.parse_args().production)
