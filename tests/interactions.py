"""Functional tests for the static site. Run with python3 -B tests/interactions.py."""
import shutil
import threading
import unittest

from layout import QuietHandler, ThreadingHTTPServer, sync_playwright


class BrowserCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server = ThreadingHTTPServer(('127.0.0.1', 0), QuietHandler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(server.shutdown)
        cls.base = f'http://127.0.0.1:{server.server_port}/'
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.errors = []
        self.page = self.open_site(1280)

    def open_site(self, width):
        p = self.browser.new_page(viewport={'width': width, 'height': 812},
                                  is_mobile=width < 800, has_touch=width < 800)
        self.addCleanup(p.close)
        p.on('pageerror', lambda err: self.errors.append(str(err)))
        p.on('response', lambda r: self.errors.append(r.url) if r.status >= 400 else None)
        p.set_default_timeout(4000)
        p.goto(self.base + '#archive')
        return p

    def tearDown(self):
        self.assertEqual(self.errors, [])


class Archive(BrowserCase):
    def test_search(self):
        p = self.page
        search = p.get_by_role('searchbox', name='Search the historical archive')
        self.assertEqual(p.locator('#cards .card').count(), 102)
        p.locator('.tab[data-kind="Individual source"]').click()
        p.select_option('#period', 'Ancient World')
        p.select_option('#sort', 'creator')
        search.fill('Caesar')
        p.select_option('#region', 'Gaul and Roman Republic')
        p.select_option('#type', 'Military commentary')
        p.select_option('#evidence', 'Participant; commander')
        for action in (lambda: search.press('Enter'), lambda: p.click('#searchBtn')):
            action()
            self.assertEqual(p.locator('#cards .card').count(), 1)
            self.assertEqual(p.locator('#cards h3').inner_text(), 'The Gallic War')
            self.assertEqual(p.locator('.tab.active').get_attribute('data-kind'), 'Individual source')
            self.assertEqual(p.locator('#filters select').evaluate_all('els => els.map(e=>e.value)'),
                             ['Ancient World', 'Military commentary', 'Participant; commander',
                              'Gaul and Roman Republic', 'creator'])
        p.click('#clear')
        self.assertEqual(p.locator('#cards .card').count(), 102)

    def test_details_keyboard(self):
        p = self.page
        for key in ('A001', 'E010', 'A002'):
            p.fill('#q', key)
            trigger = p.locator(f'.save[data-detail="{key}"]')
            trigger.focus()
            p.keyboard.press('Enter')
            self.assertTrue(p.get_by_role('dialog').is_visible())
            self.assertEqual(p.evaluate('document.activeElement.id'), 'closeModal')
            self.assertIn(key, p.inner_text('#modalContent'))
            p.keyboard.press('Tab')
            self.assertTrue(p.evaluate("document.activeElement.closest('dialog') !== null"))
            p.keyboard.press('Escape')
            self.assertFalse(p.is_visible('#modal'))
            self.assertTrue(trigger.evaluate('el=>document.activeElement===el'))

    def test_library(self):
        p = self.page
        p.click('#exploreMenu summary')
        p.click('#mainNav a[href="#library"]')
        badges = p.locator('#readingLibrary small').all_text_contents()
        self.assertEqual(badges.count('Complete book'), 9)
        self.assertEqual(badges.count('Brief quotation'), 1)
        self.assertEqual(badges.count('Source link'), 1)
        for key in p.evaluate('Object.keys(readingTexts)'):
            p.locator(f'#readingLibrary [data-event-id="{key}"]').evaluate('el=>el.click()')
            self.assertTrue(p.url.endswith('#read-' + key))
            book = p.evaluate('id=>readingTexts[id].book', key)
            if book:
                self.assertEqual(p.locator('.complete-book').get_attribute('href'), book)
            else:
                self.assertGreater(len(p.inner_text('#readingText')), 50)
            p.locator('#readingDetails').evaluate('el=>el.click()')
            self.assertIn('Source edition', p.inner_text('#modalContent'))
            p.keyboard.press('Escape')
            p.locator('#closeReader').evaluate('el=>el.click()')
        self.assertTrue(p.is_visible('#library'))

    def test_era_and_reading_links(self):
        p = self.page
        p.click('#exploreMenu summary')
        p.click('#mainNav a[href="#timeline"]')
        p.click('[data-period="Age of Revolutions"]')
        self.assertEqual(p.locator('#cards .card').count(), 9)
        p.locator('#cards [data-event-id="C009"]').click()
        self.assertTrue(p.url.endswith('#read-C009'))
        for key, title in [('E004', 'SEPTEMBER 1666'), ('E005', 'JUNE 1665')]:
            p.goto(self.base + '#read-' + key)
            link = p.locator('#reader a[href*=".xhtml"]')
            link.click()
            self.assertEqual(p.locator(':target').inner_text().strip(), title)

    def test_geography_and_time(self):
        p = self.page
        p.click('#exploreMenu summary')
        p.click('#mainNav a[href="#events"]')
        self.assertEqual(p.locator('[data-stop]').count(), 51)
        self.assertTrue(p.evaluate("""() => [...document.querySelectorAll('[data-stop]')].every((el,i)=>{
          el.click();
          return document.querySelector('#eventPreview button').dataset.eventId===events[i][3];
        })"""))
        p.click('#exploreMenu summary')
        p.click('#mainNav a[href="#places"]')
        self.assertEqual(p.locator('[data-pin]').count(), 61)
        p.locator('[data-pin]').first.press('Enter')
        self.assertTrue(p.locator('#mapPreview button').first.is_visible())
        self.assertEqual(p.evaluate("""() => [...document.querySelectorAll('[data-pin]')].flatMap(pin=>{
          pin.dispatchEvent(new MouseEvent('click',{bubbles:true}));
          return [...document.querySelectorAll('#mapPreview button')].map(b=>b.dataset.eventId);
        }).sort()"""), p.evaluate("data.filter(x=>Number.isFinite(x.latitude)).map(x=>x.id).sort()"))
        p.click('#mapPlus')
        self.assertTrue(p.evaluate("mapScroll.scrollWidth>mapScroll.clientWidth"))
        p.click('#mapReset')
        p.locator('[data-region-link="Global"]').click()
        self.assertEqual(p.locator('#cards .card').count(), 2)

    def test_mobile(self):
        for width in (320, 375, 390, 768):
            with self.subTest(width=width):
                p = self.open_site(width)
                for route in ('home','library','events','places','timeline','daily','about','archive'):
                    if route == 'home':
                        p.tap('.archive-name')
                    else:
                        p.tap('#exploreMenu summary')
                        p.tap(f'#mainNav a[href="#{route}"]')
                    p.wait_for_selector('#'+route, state='visible')
                    self.assertLessEqual(p.evaluate('document.documentElement.scrollWidth'), width+1)
                p.tap('#filterToggle')
                p.select_option('#period', 'Age of Revolutions')
                p.fill('#q','C009')
                p.tap('#searchBtn')
                p.tap('.save[data-detail=C009]')
                p.tap('#modalContent button')
                self.assertTrue(p.url.endswith('#read-C009'))
                p.tap('#larger')
                p.tap('a.complete-book')
                p.tap('ol a:first-child >> nth=0')
                p.wait_for_selector('.book-nav')
                self.assertEqual(p.evaluate('getComputedStyle(document.body).fontSize'), '20px')
                p.tap('.book-nav a[rel=next]')
                p.wait_for_url('**/*-5.htm.xhtml')
                self.assertIn('CHAPTER II',p.inner_text('body'))
                p.tap('.book-nav a[rel=prev]')
                p.wait_for_url('**/*-4.htm.xhtml')
                p.get_by_role('link',name='Contents',exact=True).first.tap()
                p.wait_for_url('**/douglass/index.html')
                self.assertIn('Front matter', p.inner_text('body'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
