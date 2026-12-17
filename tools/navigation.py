"""One primary navigation for the catalogue, reading pages and EPUB web copies."""
from html import escape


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
    return (f'<link rel="stylesheet" href="{root}navigation.css" />'
            f'<script defer="defer" src="{root}navigation.js"></script>')


def book_header(path):
    # Keep all original text and book navigation intact in the seven source folders.
    data = path.read_bytes()
    if path.suffix == '.xhtml':
        pos = data.index(b'>', data.index(b'<body')) + 1
    else:
        pos = data.index(b'</style>') + len(b'</style>')
    block = '<!--archive-menu-->' + masthead(current='books') + '<!--/archive-menu-->'
    path.write_bytes(data[:pos] + block.encode() + data[pos:])
