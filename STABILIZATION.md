# The Human History Archive 4.9.1

## Preview

From the repository root on the development branch, run
`python3 -m http.server 8000 --bind 127.0.0.1`. Open
`http://127.0.0.1:8000/` in a browser on that computer. Stop with Ctrl+C.
There is no build step. Serve XHTML as `application/xhtml+xml`. Keep the
seven book directories beside `index.html`, `reading.css` and `reading.js`.

Try these review paths.

- In `/#archive`, choose Ancient World and search for Caesar. Compare
  Enter with the search button. Clear filters should restore 102 results.
  Open Record details by keyboard, Tab through the links and press Escape.
- In `/#library`, check the nine complete-book links and two excerpts.
  Three records share the Pepys edition. Try `/#read-E004` for September
  1666 and `/#read-E005` for June 1665. Both retain the full contents link.
- Open `/#read-C009`, change the type size and follow the book link.
  Compare the first two chapters at phone and desktop widths.
- Check `/caesar/` for the index continuation and `/douglass/` for front
  matter. Try zoom and region browsing in `/#places`, event previews in
  `/#events`, and period filtering in `/#timeline`.

## Changes

- All seven supplied book editions now share responsive reading styles.
  Wide tables scroll independently. The 158 XHTML files include viewport
  settings and links back to the contents and library. Previous and next
  part links follow the publication reading order across 91 text files,
  skipping separate image wrappers. A part can contain multiple chapters.
  Use Contents for individual chapter or diary-month links.
- The landing pages retain the original chapter anchors, covers, sources
  and navy, parchment and gold palette. The archive does not alter the
  historical body text or illustration files. Reading size is stored
  locally under `archive.readingSize` when browser storage permits.
- Library labels and catalogue availability distinguish the nine book
  references from the two excerpts. Record details and Read on site have
  separate actions. The keyboard-accessible native dialog displays both
  the catalogue source and the supplied reading source where applicable.
  The search field has an accessible name. Submitting keeps the query,
  sort, category and filters. Clear filters works independently of tabs.
- The 51 timeline entries retain their original links. The map fits its
  initial container. Shared coordinates expose the individual region names.
  Region browsing includes records without a map point.

## Editorial decisions and limits

**Complete edition** means the supplied digital edition. Neither historical
metadata nor individual transcriptions have been independently authenticated
against every original. The Pepys editor acknowledges omitted passages in
the introductory matter of Gutenberg 4200. Franklin's autobiography was
unfinished. Caesar's supplied volume includes other commentaries and
continuators. Existing credits and rights notes remain attached to the
records. Check edition and local reuse terms separately, including images.

**Period corrections** use the archive's existing 1750–1850 range for the
Age of Revolutions. C004 (1785–1812), E010 (1795–1797), E011 (1768–1771)
and C009 (circa 1818–1845) fall in that range. Y001 and Y007 use the listed
1843 and 1841 publication dates alongside the recorded events. These are
browsing categories. Broad, ambiguous and cross-period cases such as E003,
C010 and E013 were left for review. No event or publication dates changed.

**Locations** remain approximate. We withheld 27 points pending better
evidence. These include the Sahara default (20, 0), repeated US and
European centroids (39, −98), (38, −97), (50, 15), (48, 15), the Rome
points for A002 and A003, and the unsupported single points for the
multi-location E011 and C012. No replacement coordinates were assigned.
75 records remain on 61 marker groups. The region list and search still
cover all 102 records. Remaining pins have not all been verified. Zoom or
use the region list where nearby markers overlap.

**John Boston** records C005 and C011 have matching author, recipient,
year, event and a shared National Archives exhibit URL. There is no
item-level identifier in either record. A request for the cited exhibit
returned HTTP 403 in the review environment. Both records remain flagged
as possible duplicates until item identity can be verified.

**Remaining limits** include search of metadata and indexed excerpts only,
no full-book text index, no independent external link or image-rights
audit and no real-device Safari or screen-reader certification.

## Regression checks

Run from the repository root with a Git checkout containing baseline
`d3ee32e4498eebdb5f7de56410e4807a5b3a6dcc`. The content tests need only
Python 3 and Git. Browser tests use Python Playwright and Chromium. In a
fresh environment, install Playwright in a virtual environment with
`python3 -m pip install playwright` and `python3 -m playwright install chromium`.
The scripts prefer a system `chromium` if present. They start temporary
loopback servers and do not require a production deployment.

```sh
python3 -B tests/content.py
python3 -B tests/interactions.py
python3 -B tests/layout.py
git diff --check
```

- Content checks compare the book bodies apart from archive navigation,
  original contents links, catalogue source fields, excerpts, timeline,
  manifests, target fragments, assets and publication order.
- Interaction checks cover search, modal focus, Escape, the library,
  timeline, map, era navigation, direct diary links, and touch navigation
  at 320, 375, 390 and 768 CSS pixels.
- Layout checks load 165 pages at each of 320, 390 and 1280 CSS pixels.
  They detect failed loads, XML errors, missing images, scaling and
  horizontal page overflow. Chromium emulation does not substitute for
  testing on physical iOS and Android devices.
