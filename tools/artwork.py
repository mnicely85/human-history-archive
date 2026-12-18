"""Apply the image decisions to generated files only, before link validation."""
import csv
import hashlib
import re
from html import escape
from pathlib import Path

from covers import DESIGNS, cover_svg, cover_url, embedded_svg
from validate import ROOT, require

with (ROOT / 'rights/phase1.csv').open(newline='') as source:
    REGISTER = list(csv.DictReader(source))
ORIGINALS = {r['PublicPath']: r for r in REGISTER if r['PublicPath']}
HOLDS = {path: r for path, r in ORIGINALS.items()
         if r['Priority'] == 'Review first' and r['Finding'] != 'Caption error'}
COVERS = {path: 'covers/' + r['Edition'] + '.svg' for path, r in HOLDS.items()
          if r['Finding'] == 'Digital cover unresolved'}
HELD_HASHES = {r['FileSHA256'] for r in REGISTER if not r['PublicPath'] or r['PublicPath'] in HOLDS}
HOTEL = 'Mrs. Seacole’s Hotel in the Crimea'
require(len(HOLDS) == 19 and len(COVERS) == 6, 'Check image hold decisions')


def redirects():
    return ''.join(f"/{path} /{COVERS.get(path, 'pages/'+r['Edition']+'.html#sources')} 302\n"
                   for path, r in HOLDS.items())


def transform(markup, folder, cover=None):
    """Change only the affected asset tags, retaining destinations and fragment IDs."""
    def replace(match):
        tag = match[0]
        attr = re.search(r'(?:src|href)="([^"]+)"', tag)
        if not attr:
            return tag
        path = folder + '/' + attr[1]
        if path == 'seacole/3067516574683428888_seacole01.png':
            return tag.replace('alt=""', f'alt="{HOTEL}"')
        if path not in HOLDS:
            return tag
        if path in COVERS:
            tag = tag.replace(attr[1], '../' + COVERS[path])
            tag = re.sub('image/(jpeg|png|x-cover)', 'image/svg+xml', tag)
            return re.sub('alt="[^"]*"', 'alt="Archive cover"', tag)
        if tag.startswith('<item '):
            return ''
        require(tag.startswith('<img '), 'Unexpected held reference ' + tag)
        marker = re.search(r' id="[^"]*"', tag)
        ident = marker[0] if marker else ''
        finding = HOLDS[path]['Finding']
        if finding == 'Digital addition':
            return f'<span class="open-plate"{ident}>Open full-size illustration</span>'
        if finding == 'Digital origin unclear':
            direction = 'left' if path.endswith(('para.jpg', 'l.jpg')) else 'right'
            return f'<span aria-hidden="true" class="brace brace-{direction}"{ident}></span>'
        require(finding in ('Binding unresolved', 'Publisher mark'), 'Unknown hold ' + path)
        return f'<span{ident}></span>'

    markup = re.sub(r'<(?:item|link|img|image)\b[^>]*>', replace, markup)
    markup = re.sub(r' aria-label="Source cross-reference [^"]+"(?=[^>]*>\s*<span class="open-plate")', '', markup)
    markup = re.sub(r'(<img src="\.\./covers/[^"]+" alt="Archive cover"><figcaption>)[^<]*',
                    r'\1Cover designed for The Human History Archive.', markup)

    # Keep OPF paths and icon links intact. Embed only the visible cover.
    if cover:
        markup = re.sub(r'((?:src|xlink:href)=")\.\./covers/[^"]+\.svg"',
                        lambda match: match[1] + cover + '"', markup)
    return markup


def check_assets(dest, vectors):
    for asset in dest.rglob('*'):
        if asset.suffix.lower() not in {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.avif', '.svg'}:
            continue
        name = asset.relative_to(dest).as_posix()
        if name in vectors:
            require(asset.read_bytes() == vectors[name], 'Changed vector ' + name)
            continue
        digest = hashlib.sha256(asset.read_bytes()).hexdigest()
        require(digest not in HELD_HASHES and name in ORIGINALS and name not in HOLDS
                and ORIGINALS[name]['FileSHA256'] == digest, 'Unreviewed or held image ' + name)


def prepare(dest, books):
    vectors = {'archive-icon.svg': (ROOT / 'archive-icon.svg').read_bytes()}
    (dest / 'covers').mkdir()
    for book in books:
        key = book['id']
        if key in DESIGNS:
            file = f'covers/{key}.svg'
            vectors[file] = cover_svg(book).encode()
            (dest / file).write_bytes(vectors[file])
        if book.get('path'):
            folder = dest / book['path']
            for path in folder.iterdir():
                if path.suffix not in ('.html', '.xhtml', '.opf'):
                    continue
                text = transform(path.read_text(), folder.name, cover_url(book))
                if path.suffix != '.opf':
                    text = text.replace('<!--/archive-menu-->', licence(book) + '<!--/archive-menu-->')
                path.write_text(text)
        elif key in {'pg-4361', 'pg-57306'}:
            path = dest / book['url']
            path.write_text(transform(path.read_text(), 'pages'))
    for name, row in HOLDS.items():
        path = dest / name
        if path.exists():
            require(hashlib.sha256(path.read_bytes()).hexdigest() == row['FileSHA256'], 'Changed image ' + name)
            path.unlink()  # Temporary build copy only.
    check_assets(dest, vectors)
    return {embedded_svg(data) for name, data in vectors.items() if name.startswith('covers/')}


def licence(book):
    href = '../' + book['licensePath'] + '#' + book.get('licenseAnchor', 'pg-footer-heading')
    return (f'<div class="archive-licence">{escape(book["notice"])} '
            f'<a href="{escape(href)}">Full Project Gutenberg License</a> · '
            f'<a href="{escape(book["source"])}">Get the source eBook free</a></div>')


def catalogue(readings, records, books, items):
    by_folder = {b['path']: b for b in books if b.get('path')}
    for reading in readings.values():
        if reading.get('book'):
            book = by_folder[reading['book'].split('/')[0]]
            if book['path'] == 'seacole':
                require(reading['caption'] == HOTEL, 'Verify the Seacole plate caption')
            reading.update(image=cover_url(book), caption='Archive cover · ' + book['title'])
    # Preserve both record routes. Display a quotation only with matching evidence.
    def hold(key):
        readings[key].pop('text', None)
        readings[key]['sourceOnly'] = True
        records[key]['full_text_status'] = 'Source link only. The quotation is withheld pending edition and permissions checks.'
    hold('E010')
    if 'orders-after-dark' in items:
        article = items['orders-after-dark']
        quote = readings['X005']
        require(any(quote['text'] in group for section in article['sections'] for group in section['passages'])
                and quote['url'] == article['externalNotice']['source'], 'Unmatched X005 passage')
        quote['notice'] = article['externalNotice']['notice']
        quote['terms'] = 'pages/orders-after-dark.html#source-licence'
    else:
        hold('X005')
