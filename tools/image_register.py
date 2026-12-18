"""Export a private phase-two register, optionally rechecking the supplied Northup EPUB."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET

from artwork import REGISTER, COVERS, HOLDS
from covers import DESIGNS, cover_svg
from validate import ROOT, require

NORTHUP = json.loads((ROOT / 'rights/northup.json').read_text())


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify_northup(path):
    package = digest(path.read_bytes())
    rows = [r for r in REGISTER if r['Edition'] == NORTHUP['edition']]
    with ZipFile(path) as archive:
        manifest = ET.fromstring(archive.read('OEBPS/content.opf'))
        images = {'OEBPS/' + item.get('href') for item in manifest.findall('.//{*}item')
                  if item.get('media-type').startswith('image/')}
        require(images == {r['Original'] for r in rows}, 'Northup manifest mismatch')
        for row in rows:
            require(row['PackageSHA256'] == package and not row['PublicPath']
                    and digest(archive.read(row['Original'])) == row['FileSHA256'],
                    'Unmatched Northup image ' + row['Original'])
    print('Northup package, manifest and', len(rows), 'withheld image hashes verified')


def decision(row):
    name = row['PublicPath']
    if row['Edition'] == NORTHUP['edition']:
        key = row['Original'].split('_')[-1]
        return 'Withheld', NORTHUP['parts'][key] + ' ' + NORTHUP['decision']
    if not name:
        return 'Withheld', row['Next']
    if name in COVERS:
        return 'Withheld', 'The archive created a new cover because the original cover’s rights were unclear.'
    if name in HOLDS:
        return 'Withheld', {
            'Digital addition': 'Accessible full-size links replace the graphics.',
            'Digital origin unclear': 'The original symbols are now displayed as text.',
            'Binding unresolved': 'Verify source photography before release.',
            'Publisher mark': 'Historical publisher device omitted pending review.',
        }[row['Finding']]
    if row['Finding'] == 'Caption error':
        return 'In edition', 'Corrected hotel caption. Catalogue now uses the archive binding.'
    if row['Priority'] == 'Reading reuse':
        return 'In edition', 'Removed standalone reading use. Keep with source edition.'
    return 'In edition', row['Next']


def rows(site):
    titles = {r['id']: r for r in json.loads((site / 'pages/search.json').read_text())}
    for source in REGISTER:
        status, note = decision(source)
        path = source['PublicPath']
        if path:
            file = site / path
            require((not file.exists()) if status == 'Withheld' else
                    file.is_file() and digest(file.read_bytes()) == source['FileSHA256'], path)
        evidence = NORTHUP['evidence'] if source['Edition'] == NORTHUP['edition'] else source['Evidence']
        label = 'Curly brackets' if source['Finding'] == 'Digital origin unclear' else source['Label']
        yield (status, source['Edition'], label, note, source['Commercial'],
               path if status != 'Withheld' else '', source['Original'], source['FileSHA256'],
               source['Credit'], evidence, source['Source'], source['Locator'], source['PackageSHA256'])
    for key in DESIGNS:
        if key not in titles:
            continue
        path = f'covers/{key}.svg'
        data = (site / path).read_bytes()
        require(data == cover_svg(titles[key]).encode(), 'Cover differs from design ' + key)
        yield ('Archive cover', key, titles[key]['title'], 'Original digital binding',
               'Archive presentation', path, '', digest(data), 'The Human History Archive',
               'Original vector geometry and typography', 'tools/covers.py', key, '')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--northup', type=Path)
    args = cli.parse_args()
    if args.northup:
        verify_northup(args.northup)
    entries = list(rows(ROOT / 'dist'))
    with (ROOT / 'phase2-images.csv').open('w', encoding='utf-8-sig', newline='') as out:
        writer = csv.writer(out, lineterminator='\n')
        writer.writerow(['Preview decision', 'Edition', 'Label', 'Action', 'Reuse', 'Preview path',
                         'Original', 'File SHA256', 'Credit', 'Evidence', 'Source', 'Locator', 'Package SHA256'])
        writer.writerows(entries)
    print(len(entries), 'rows written')
    reviews = [(r['Title'], r['Priority']) for r in REGISTER]
    reviews.extend((r[1], 'Archive cover') for r in entries if r[0] == 'Archive cover')
    report = [entry + review for entry, review in zip(entries, reviews, strict=True)]
    template = (ROOT / 'tools/register.html').read_text()
    payload = json.dumps(report, ensure_ascii=False).replace('<', r'\u003c')
    (ROOT / 'phase2-images.html').write_text(template.replace('__REGISTER__', payload))
