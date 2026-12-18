"""Offline regression checks. Run from the repository root with Python 3."""
import base64
import json
import re
import subprocess
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote, urlsplit

BASE = "d3ee32e4498eebdb5f7de56410e4807a5b3a6dcc"  # Version 4.9
HOME = Path("dist/pages/data.js").read_text()
EDITIONS = sorted(Path('.').glob('*/content.opf'))


def original(path):
    return subprocess.check_output(['git', 'show', f'{BASE}:{path}']).decode()


def dataset(html, name):
    text = re.split(r'const ' + name + r'\s*=\s*', html, maxsplit=1)[1]
    return json.JSONDecoder().raw_decode(text)[0]


def supplied_body(text):
    # Ignore only the archive navigation immediately after the opening body.
    body = text.split('<body', 1)[1].split('>', 1)[1].split('</body>')[0]
    return re.sub(
        r'^\s*(?:<nav class="book-nav".*?</nav>|'
        r'<a [^>]*class="archive-back".*?</a>|'
        r'<div [^>]*class="archive-nav".*?</div>)', '', body, count=1
    ).strip()


class Content(unittest.TestCase):
    def test_catalogue(self):
        rows = dataset(HOME, 'data')
        records = {x['id']: x for x in rows}
        self.assertEqual(len(records), 102)
        self.assertEqual(len(rows), len(records))
        old = original('index.html')
        for before in dataset(old, 'data'):
            after = records[before['id']]
            for k in before.keys() - {'period', 'latitude', 'longitude', 'verification_status', 'full_text_status'}:
                self.assertEqual(before[k], after[k], (before['id'], k))
            coords = (after['latitude'], after['longitude'])
            self.assertIn(coords, [(None, None), (before['latitude'], before['longitude'])])
            self.assertNotIn(coords, [(20, 0), (39, -98), (38, -97), (50, 15), (48, 15)])
        for key in ('C004', 'E010', 'E011', 'C009', 'Y001', 'Y007'):
            self.assertEqual(records[key]['period'], 'Age of Revolutions')
        for key in ('C005', 'C011'):
            self.assertIn('Possible duplicate', records[key]['verification_status'])
        self.assertEqual(dataset(HOME, 'events'), dataset(old, 'events'))
        self.assertTrue(all(event[3] in records for event in dataset(HOME, 'events')))
        readings = dataset(HOME, 'readingTexts')
        self.assertEqual(len(readings), 11)
        self.assertEqual(len({r['book'] for r in readings.values() if 'book' in r}), 7)
        for key, before in dataset(old, 'readingTexts').items():
            reading = readings[key]
            source = json.loads(Path("content/readings.json").read_text())[key]
            self.assertEqual(before['text'], source['text'])
            expected = {k:v for k,v in before.items() if k not in ('image','caption')}
            if key == 'E010':
                expected.pop('text')
                self.assertTrue(reading['sourceOnly'])
                self.assertNotIn('text', reading)
                self.assertNotIn(source['text'], HOME)
            self.assertTrue(expected.items() <= reading.items())
            if 'book' in reading:
                self.assertIn('Complete supplied', records[key]['full_text_status'])
                self.assertTrue(Path(reading['book']).is_file())
                prefix, data = reading['image'].split(',', 1)
                self.assertEqual(prefix, 'data:image/svg+xml;base64')
                edition, = [row for row in json.loads(Path('content/editions.json').read_text())
                            if row['path'] == Path(reading['book']).parent.name]
                self.assertEqual(base64.b64decode(data, validate=True),
                                 Path('dist/covers', edition['id']+'.svg').read_bytes())
            else:
                self.assertIn('Source link only' if key == 'E010' else 'Excerpt', records[key]['full_text_status'])
            if 'section' in reading:
                index = Path(reading['book'])
                self.assertIn(str(Path(reading['section']).relative_to(index.parent)), index.read_text())

    def test_preservation(self):
        self.assertEqual(len(EDITIONS), 7)
        self.assertEqual(len(list(Path('.').glob('*/*.xhtml'))), 158)
        for opf in EDITIONS:
            for path in opf.parent.glob('*.xhtml'):
                with self.subTest(path=path):
                    self.assertEqual(supplied_body(path.read_text()), supplied_body(original(path)))
            # Preserve all binary assets, edition metadata and source styles.
            changed = subprocess.check_output([
                'git', 'diff', '--name-only', BASE, '--', str(opf.parent)
            ], text=True).splitlines()
            self.assertFalse([p for p in changed if not p.endswith(('.xhtml', '/index.html'))])

    def test_navigation(self):
        for opf in EDITIONS:
            root = opf.parent
            xml = ET.parse(opf)
            manifest = {item.get('id'): root / item.get('href') for item in xml.findall('.//{*}item')}
            for path in manifest.values():
                self.assertTrue(path.is_file(), path)
            parts = [manifest[ref.get('idref')] for ref in xml.findall('.//{*}itemref')]
            parts = [p for p in parts if 'wrap' not in p.name]
            index = (root / 'index.html').read_text()
            old_urls = re.findall(r'href="([^"]+)"', original(root / 'index.html'))
            self.assertTrue(set(old_urls) <= set(re.findall(r'href="([^"]+)"', index)))
            for i, path in enumerate(parts):
                self.assertIn(path.name, index, path)
                xml = ET.parse(path)
                nav = xml.find('.//{*}nav[@class="book-nav"]')
                links = {a.get('rel'): a.get('href') for a in nav}
                self.assertEqual(links.get('prev'), parts[i-1].name if i else None)
                self.assertEqual(links.get('next'), parts[i+1].name if i+1 < len(parts) else None)
            ids = {}
            for path in root.glob('*.xhtml'):
                xml = ET.parse(path)
                self.assertIsNotNone(xml.find('.//{*}meta[@name="viewport"]'), path)
                ids[path] = {e.get('id') for e in xml.iter()}
            for path in [root / 'index.html', *ids]:
                for url in re.findall(r'(?:href|src)="([^"]+)"', path.read_text()):
                    ref = urlsplit(url)
                    if ref.scheme or ref.netloc:
                        continue
                    target = root / unquote(ref.path) if ref.path else path
                    self.assertTrue(target.is_file(), (path, url))
                    if ref.fragment and target in ids:
                        self.assertIn(unquote(ref.fragment), ids[target], (path, url))


if __name__ == '__main__':
    unittest.main(verbosity=2)
