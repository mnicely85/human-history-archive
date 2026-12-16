"""Run from repository root with Playwright and Chromium available."""
import os
import shutil
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright


class QuietHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=os.environ.get("TEST_SITE", "dist"), **kwargs)

    def log_message(self, *args):
        pass


def check_books(browser, base, width):
    page = browser.new_page(viewport={"width": width, "height": 844},
                            is_mobile=width < 800, has_touch=width < 800)
    failures = []
    page.on('pageerror', lambda error: failures.append(str(error)))
    page.on('response', lambda r: failures.append(r.url) if r.status >= 400 else None)
    site = Path(os.environ.get("TEST_SITE", "dist"))
    paths = sorted(path.relative_to(site) for path in site.rglob("*")
                   if path.suffix in (".html", ".xhtml"))
    if not paths:
        raise ValueError("Build the site before testing layouts")
    for path in paths:
        page.goto(base + str(path))
        problem = page.evaluate("""() => {
            const root = document.documentElement;
            if (document.querySelector('parsererror')) return 'XML error';
            if ([...document.images].some(img => !img.naturalWidth && (img.complete || img.loading !== "lazy"))) return 'image missing';
            if (Math.abs(visualViewport.scale - 1) > .01) return 'scaled viewport';
            if (root.scrollWidth > innerWidth + 1) {
                let node = [...document.querySelectorAll('body *')].find(el =>
                    el.getBoundingClientRect().right > innerWidth + 1 && !el.closest('table,pre'));
                return [root.scrollWidth, node?.outerHTML.slice(0, 130)];
            }
        }""")
        if problem:
            failures.append((str(path), problem))
    page.close()
    print(width, len(paths), 'pages, problems:', len(failures), failures[:10], flush=True)
    return failures


if __name__ == '__main__':
    with ThreadingHTTPServer(('127.0.0.1', 0), QuietHandler) as server, sync_playwright() as pw:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        base = f'http://127.0.0.1:{server.server_port}/'
        failures = []
        for width in (320, 390, 1280):
            failures.extend(check_books(browser, base, width))
        browser.close()
        server.shutdown()
        if failures:
            raise SystemExit(1)
