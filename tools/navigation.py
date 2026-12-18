"""One primary navigation for the catalogue, reading pages and EPUB web copies."""
from base64 import b64encode
from html import escape
from pathlib import Path


# Keep the shared masthead usable even when the preview drops asset requests.
_ROOT = Path(__file__).resolve().parents[1]
_ICON = b64encode((_ROOT / "archive-icon.svg").read_bytes()).decode("ascii")
_STYLE = (_ROOT / "navigation.css").read_text().replace(
    'url("archive-icon.svg")', f'url("data:image/svg+xml;base64,{_ICON}")'
)


def masthead(home=False, current=''):
    root = '' if home else '../'
    index = '' if home else '../index.html'
    pages = root + 'pages/'

    def destination(path, label, active=False, in_menu=False):
        state = ' aria-current="page"' if active else ''
        if in_menu:
            state += f' aria-label="{escape(label)}"'
        return f'<a href="{escape(path)}"{state}>{label}</a>'

    explore = [
        (index+'#archive', 'Search the archive'),
        (pages+'documents.html', 'Documents'),
        (index+'#places', 'World map'),
        (index+'#events', 'Timeline'),
        (index+'#timeline', 'Historical eras'),
        (index+'#daily', 'Daily reading'),
        (index+'#library', 'Catalogue readings'),
        (index+'#about', 'About the archive'),
    ]
    return f'''<div class="archive-mast">
<a class="archive-name" href="{index}#home">The Human History Archive</a>
<nav id="mainNav" aria-label="Main">
{destination(pages+'articles.html','Short Reads',current=='articles')}
{destination(pages+'books.html','Books',current=='books')}
<details id="exploreMenu"><summary>Explore</summary>
<div>{''.join(destination(*item, in_menu=True) for item in explore)}</div></details>
{destination(pages+'shelf.html','My Shelf',current=='shelf')}
</nav></div>'''


def assets(root):
    return (f'<style id="archive-navigation">{_STYLE}</style>'
            f'<script defer="defer" src="{root}navigation.js"></script>')


def book_header(path):
    # Keep all original text and book navigation intact in the seven source folders.
    data = path.read_bytes()
    if path.suffix == '.xhtml':
        pos = data.index(b'>', data.index(b'<body')) + 1
    else:
        # The generated metadata now has its own style block. The original
        # contents page starts after the edition's last style block.
        pos = data.rindex(b'</style>') + len(b'</style>')
    block = '<!--archive-menu-->' + masthead(current='books') + '<!--/archive-menu-->'
    path.write_bytes(data[:pos] + block.encode() + data[pos:])
