"""Original archive bindings for web display. All geometry is drawn here."""
from base64 import b64encode
from html import escape

# Stable shelf numbers identify the digital editions, independent of their sort order.
# Line breaks and sizes are editorial. Display the complete catalogue title alongside.
DESIGNS = {
    "pg-10636": ("XVIII", "The Travels of|Marco Polo", 50, "VOLUME I", "compass"),
    "pg-12410": ("XIX", "The Travels of|Marco Polo", 50, "VOLUME II", "compass"),
    "pg-1170": ("XX", "Anabasis", 66, "", "laurel"),
    "pg-2680": ("XXI", "Meditations", 58, "", "book"),
    "pg-45631": ("XXII", "Twelve Years|a Slave", 52, "", "oak"),
    "pg-5199": ("XXIII", "South!", 72, "", "ship"),
    "pg-337": ("XIII", "Indian|Boyhood", 55, "", "oak"),
    "pg-60908": ("XIV", "A Diary|from Dixie", 55, "", "quill"),
    "pg-50219": ("XV", "A Journal of the|Disasters in|Affghanistan", 44, "1841–2", "compass"),
    "pg-17816": ("XVI", "Letters|from Egypt", 54, "", "letter"),
    "pg-74723": ("XVII", "The First Voyage|Round the World", 42, "BY MAGELLAN", "ship"),
    'pg-10657': ('I', 'De Bello|Gallico', 57, 'AND OTHER COMMENTARIES', 'laurel'),
    'pg-23': ('II', 'Narrative of|the Life of|Frederick Douglass', 39, 'AN AMERICAN SLAVE', 'book'),
    'pg-15399': ('III', 'The Interesting|Narrative', 47, '', 'ship'),
    'pg-20203': ('IV', 'Autobiography', 47, '', 'kite'),
    'pg-4367': ('V', 'Personal|Memoirs', 56, '', 'star'),
    'pg-4200': ('VI', 'The Diary of|Samuel Pepys', 49, '', 'quill'),
    'pg-23031': ('VII', 'Wonderful|Adventures of|Mrs. Seacole', 48, 'IN MANY LANDS', 'cup'),
    'chesney-1921': ('VIII', 'The Journal of|Alexander Chesney', 39, '', 'compass'),
    'pg-41218': ('IX', 'The Diary of|John Evelyn', 50, 'VOLUME I', 'oak'),
    'pg-4361': ('X', 'Memoirs of|General Sherman', 42, '', 'bridge'),
    'pg-57306': ('XI', 'My Day', 69, 'REMINISCENCES OF A LONG LIFE', 'sun'),
    'pg-8901': ('XII', 'Letters and|Journals', 55, 'VOLUME I', 'letter'),
}

# Small gilded line ornaments in a 120-unit roundel centred on the origin.
EMBLEMS = {
    'laurel': 'M-21 39Q49 16 25-40M8 27Q4 12 13 3Q19 16 8 27M23 11Q12 1 17-13Q28-6 23 11M29-9Q15-16 14-29Q28-24 29-9M29-21Q40-33 25-43Q24-31 29-21M28-2Q41-17 44-12Q44-1 28-2M20 16Q35 1 43 6Q39 18 20 16M3 28Q21 20 32 29Q19 36 3 28',
    'book': 'M0-18Q-21-32-40-24V22Q-21 15 0 29Q21 15 40 22V-24Q21-32 0-18V29M-46-17V29Q-20 22 0 35Q20 22 46 29V-17M-32-14Q-18-17-8-10M-32-3Q-18-6-8 1M-32 8Q-18 5-8 12M8-10Q18-17 32-14M8 1Q18-6 32-3M8 12Q18 5 32 8',
    'ship': 'M-43 14Q0 22 43 11L30 25H-29ZM-32 14Q-8-3-9-33V14M-5-24H22Q32-9 24 7H-5Q2-8-5-24M8-42V-25M8-42L30-38L8-33M8 7V17M27-14L42 5H30M-35 34Q-24 27-13 34T9 34T31 34',
    'kite': 'M-21-15L5-42L35-15L7 21ZM5-42L7 21M-21-15L35-15M7 21C-6 48-36 1-32 24Q-28 45 13 37M22 5L27 14L21 15L26 26M-34-21L-40-11H-33L-39 1',
    'star': 'M0-45L10-14L43-14L16 5L26 37L0 17L-26 37L-16 5L-43-14L-10-14ZM0 0V-45M0 0L43-14M0 0L26 37M0 0L-26 37M0 0L-43-14M-10-14L0 0L10-14M16 5L0 0V17M-16 5L0 0',
    'quill': 'M-36 35L27-30M-20 19Q-23-25 39-40Q36-19 22-8L12-5L20-4Q8 11-20 19M-9 7L-7-10M0-2L3-20M-9 7L9 4M-24 34Q-11 23 7 30T37 30',
    'cup': 'M-37-12H30Q30 20 6 24H-13Q-37 17-37-12M30-7Q51-13 44 3Q40 12 23 10M-39 26H36L23 32H-25ZM-18-19C-5-28-27-29-14-38M-2-19C11-30-11-31 2-42M14-19C27-28 5-29 18-38M-34 0H27M-31 7H24',
    'compass': 'M0-46L9-9L46 0L9 9L0 46L-9 9L-46 0L-9-9ZM0-46V46M-46 0H46M9-9L31-31L15-8M-9 9L-31 31L-15 8M-9-9L-31-31L-15-8M9 9L31 31L15 8M-25 0A25 25 0 1 1 25 0A25 25 0 1 1-25 0',
    'oak': 'M-28 32Q-11 28-10 6Q-34 18-41 0Q-45-11-34-14Q-37-35-15-32Q-1-52 16-33Q39-36 34-14Q48-9 39 7Q29 19 11 8Q10 25 28 32ZM0 29V-18M0 7L-23-12M0-1L21-20M-10-1L-25-1M12-12H25M-35 38H34',
    'bridge': 'M-45-6H45V2H-45ZM-41 21V2H-34V21M-34 21C-31-4-8-4-5 21M-5 21H5M5 21C8-4 31-4 34 21M34 21V2H41V21M-30-6V-32H-22V-6M22-6V-32H30V-6M-22-29Q0 2 22-29M-44-10L-30-29M44-10L30-29M-37 29H37M-21 36H19',
    'sun': 'M-43 9H43M-24 8A24 24 0 0 1 24 8M-37 18H-7M2 18H34M-28 27H17M-13 35H11M0-22V-46M-12-20L-21-37M12-20L21-37M-22-12L-36-25M22-12L36-25M-29-2L-45-7M29-2L45-7',
    'letter': 'M-40-9L0-37L40-9V30H-40ZM-40-9L-6 10M40-9L6 10M-39 29L-9 6M39 29L9 6M-7 9A7 7 0 1 0 7 9A7 7 0 1 0-7 9M-19-10H19M-10-18H10M-11-2H11',
}


def cover_svg(edition):
    author = escape(edition["author"])
    if edition["author"] == "Marco Polo and Rustichello of Pisa":
        author = 'Marco Polo<tspan x="240" dy="32">and Rustichello of Pisa</tspan>'
    roman, title, size, subtitle, motif = DESIGNS[edition['id']]
    lines = title.split('|')
    y = 411 - (len(lines)-1)*(size+6)//2 - (14 if subtitle else 0)
    type_lines = ''.join(f'<text x="240" y="{y+i*(size+6)}">{escape(line)}</text>'
                         for i, line in enumerate(lines))
    mirror = f'<path transform="scale(-1 1)" d="{EMBLEMS[motif]}"/>' if motif=='laurel' else ''
    corners = ''.join(f'<path transform="translate({x} {v}) scale({a} {b})" d="M0 70V32A32 32 0 0 0 32 0H70M7 7L18 7L7 18ZM22 22L28 28"/>'
                      for x,a in [(42,1),(438,-1)] for v,b in [(38,1),(682,-1)])
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="480" height="720" viewBox="0 0 480 720">
<title>{escape(edition["title"])} — {escape(edition["author"])} · Archive cover</title>
<defs><linearGradient id="cloth" x2="1" y2="1"><stop stop-color="#25495a"/><stop offset="1" stop-color="#102537"/></linearGradient>
<pattern id="linen" width="6" height="6" patternUnits="userSpaceOnUse"><path d="M1 0V6M0 1H6" stroke="#fff" opacity=".038"/></pattern></defs>
<rect width="480" height="720" fill="url(#cloth)"/><rect width="480" height="720" fill="url(#linen)"/>
<path stroke="#102535" stroke-width="12" d="M7 0V720"/>
<g fill="none" stroke="#dcbb78" stroke-width="2"><rect x="26" y="22" width="428" height="676"/>
<rect x="32" y="28" width="416" height="664" stroke-width="1"/>{corners}
<g transform="translate(240 212)" stroke-linejoin="round" stroke-linecap="round">
<circle r="82" stroke-width="1"/><circle r="74" stroke-dasharray="1 6"/><circle r="67"/>
<path d="M-137 0H-82M82 0H137M-143 0l-7-5-7 5 7 5zM143 0l7-5 7 5-7 5z"/>
<g transform="scale(1.15)" stroke-width="2.3"><path d="{EMBLEMS[motif]}"/>{mirror}</g></g>
<path d="M128 535H224M256 535H352M240 529L248 535L240 541L232 535Z"/></g>
<g font-family="Georgia,serif" text-anchor="middle" fill="#fff4d9">
<text x="240" y="90" fill="#eccf93" font-size="15" letter-spacing="2.2">THE HUMAN HISTORY ARCHIVE</text>
<g font-size="{size}">{type_lines}</g><text x="240" y="{y+(len(lines)-1)*(size+6)+41}" font-size="16" fill="#eccf93" letter-spacing="1.4">{subtitle}</text>
<text x="240" y="594" font-size="29" font-style="italic">{author}</text>
<text x="240" y="654" font-size="18" fill="#eccf93" letter-spacing="3">{roman}</text></g></svg>'''


def embedded_svg(data):
    """Embed the same original vector as the standalone archive cover."""
    return 'data:image/svg+xml;base64,' + b64encode(data).decode('ascii')


def cover_url(edition):
    return embedded_svg(cover_svg(edition).encode())
