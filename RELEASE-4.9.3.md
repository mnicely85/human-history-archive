# 4.9.3 · Unified reading and historical expansion

Based on merged PR #3 at 13bbbd7. This branch requires owner review before merging. Netlify builds only `dist`. Keep the authenticated review site separate. The GitHub repository is public, including staged text and the image candidate.

## Test on an iPhone

1. Open the private preview while signed in to the ChatGPT account that owns it.
2. Choose **Menu → Articles** and open **The sea! The sea!**
3. Tap **Aa** at the bottom. Try Dark, Loose and Larger. Tap Done.
4. Scroll to a passage, tap Bookmark, then tap Save.
5. Tap My shelf. Choose the bookmark to return. Follow Read the source passage and try the contents and next part links.
6. Return to My shelf to remove individual entries or clear the lists.

Settings and lists live in localStorage on this browser and origin only. The preview and live site have separate storage. Recent history holds 25 titles. A bookmark saves the page and scroll fraction. Page percentages refer to the open page, so older multi-file books restart the percentage for each file. Font, viewport and content changes can move the exact line. Removing a saved title leaves its separate bookmarks and history intact. Use browser site-data controls to also clear preferences. No account, tracking, advertising, database or analytics was added.

## Release boundary

| Measure | Production build | Review build |
|---|---:|---:|
| Catalogue records | 102 | 102 |
| Distinct works with complete supplied text | 7 | 12 |
| Edition or volume pages | 7 | 13 |
| Articles | 1 | 10 |
| Standalone documents | 1 | 1 |
| Library excerpts | 2 | 2 |
| Discovery collections | 29 | 29 |
| Timeline events | 51 | 77 |
| Distinct anniversary dates | 4 | 30 |

Both Pepys readings remain approved. All new books, selections and calendar entries await owner approval. Existing source directories remain unchanged. Review links and dates are excluded from production. Approve the two Polo volumes together and approve an article only with its cited edition available. Follow [the editorial process](PUBLISHING.md). Calendar records in `content/calendar.json` require a local source locator, rights check, status, and, for production, an approval name and source URL. Record the corresponding source URL from the edition. Dates follow the supplied text without calendar conversion. They include dates on correspondence as well as events described by participants. The geographic links refer to catalogue context, not new event coordinates.

## Source register

All six user-supplied EPUBs were staged with `tools/import_book.py`. SHA-256, OPF metadata, spine origin, headed sections, notes, internal references and Gutenberg boilerplate are preserved in the review JSON. For repeat verification run `python3 tools/verify_epubs.py /path/to/epubs` against the original files. It compares each package hash, rights, order and body text, allowing only whitespace normalization and image withholding labels. Historical headings are nested below the page title. The contents list includes physical EPUB sections and their headings. A part boundary may fall inside a chapter.

| Source and permanent catalogue link | Digital release / latest update in EPUB | Attribution and limits |
|---|---|---|
| [Anabasis 1170](https://www.gutenberg.org/ebooks/1170) | 1998-01-01 / 2024-10-29 | Xenophon, translated by Henry Graham Dakyns. Third-person narrative by a participant. |
| [Meditations 2680](https://www.gutenberg.org/ebooks/2680) | 2001-06-01 / 2026-07-13 | Marcus Aurelius, Meric Casaubon translation identified from the notes. Edition omits Casaubon’s own notes and describes textual changes. |
| [Travels I 10636](https://www.gutenberg.org/ebooks/10636) and [II 12410](https://www.gutenberg.org/ebooks/12410) | 2004-01-01 / 2025-06-11 and 2004-05-01 / 2025-07-01 | Marco Polo and Rustichello of Pisa. Henry Yule translation, Henri Cordier revision. Both volumes of the 1903 third edition with 1920 notes and addenda. Dictated account including reported material. |
| [Twelve Years a Slave 45631](https://www.gutenberg.org/ebooks/45631) | 2014-05-11 / 2024-10-24 | Solomon Northup, edited by David Wilson. Fifth Thousand, 1853. Transcriber’s changes listed in the edition. |
| [South! 5199](https://www.gutenberg.org/ebooks/5199) | 2004-02-01 / 2021-07-18 | Ernest Shackleton and expedition contributors. Gutenberg credits Geoffrey Cowling, Jose Menendez and Eric Eldred. |

Digital dates describe the exact supplied packages. Underlying print impressions and uncredited editorial roles remain uncertain where unspecified. No original manuscripts or alternate translations were collated. The supplied texts took precedence over older GITenberg files. Direct Gutenberg downloads were blocked in this workspace. No further downloads are needed. To replace a lost file on iPhone, follow its catalogue link, tap **EPUB3 (E-readers incl. Send-to-Kindle)** with images, then attach the file from Downloads. Newer editions can differ and require a new comparison.

All six OPFs identify public domain in the USA. The review covers free US access. Retain the Gutenberg terms, credit and links. Confirm local law elsewhere. Revisit commercial and trademark conditions before adding ads. This is not a worldwide rights determination. Each import retains the full licence. Selections also carry the notice and licence from their own source.

The 361 image entries across the six imports include covers and potentially repeated material. All are withheld from generated pages pending individual review. The source text and note references remain. No claim is made to a complete illustrated facsimile. [Northup’s frontispiece](content/images/northup-frontispiece.jpg) was visually checked against the supplied scan, title page and publication year. Its entry in `content/illustrations.json` records the Internet Archive image credit, source filename and US basis for reuse, including commercial reuse of the 1853 artwork. The artist remains unconfirmed. The candidate awaits editorial approval. Existing illustrations remain in place with their previous restrictions.

## Selections awaiting review

| Reading | Source |
|---|---|
| The sea! The sea! | Xenophon, the retreat to the Black Sea |
| What I learned from others | Marcus Aurelius, Book I |
| The road from Kerman | Marco Polo, volume I |
| Born a freeman | Solomon Northup, chapter I |
| The last day aboard Endurance | Ernest Shackleton, October 1915 |
| A printer’s apprentice | Benjamin Franklin, chapter II, Gutenberg 20203 |
| Why they called me mother | Mary Seacole, chapter XIII, Gutenberg 23031 |
| Learning to read | Frederick Douglass, chapter VII, Gutenberg 23 |
| Gaul in three parts | Julius Caesar, Gallic War I, Gutenberg 10657 |

The headings are editorial. Passages retain the voices and grammatical persons of the sources. The Caesar title page spells the translator MacDevitt and the Gutenberg metadata uses McDevitte. Do not silently harmonize historical wording. Notes in the source can provide essential context. All added dates are drawn from the Franklin, Equiano, Douglass, Seacole and Grant editions. This sample is geographically uneven.

## Preservation, discovery and limitations

- Babur’s 1494 start and the 1937 Nanjing event now use date-specific timeline periods. The catalogue records span broader periods and retain their original classifications. The two John Boston records still share an exhibit link without a conclusive item identifier. Both remain flagged. No unsupported map locations were restored.
- The custom domain is [humanhistoryarchive.com](https://humanhistoryarchive.com/). The production build generates canonical links, JSON-LD, sharing metadata, robots.txt and the sitemap from the origin in tools/seo.py. The previous ARCHIVE_URL setting no longer applies. Metadata is inserted into generated copies only. The source books remain unchanged.
- New volumes are single HTML pages. The largest Polo pages are several megabytes and may take longer on older phones. Search covers metadata, summaries and existing indexed excerpts. No claim of full-text indexing or physical Safari certification is made.
- Run `sh tools/check.sh` from a full checkout. It builds both sites, checks editorial gates, citations, links and original assets, exercises keyboard and touch journeys and sweeps every page at 320, 390 and 1280 pixels. Browser journeys also include 375 and 768 pixels.


## Custom domain and Search Console

The production sitemap is [https://humanhistoryarchive.com/sitemap.xml](https://humanhistoryarchive.com/sitemap.xml). It contains the homepage, About, three collections, seven book editions, both approved Pepys readings and 84 book sections. These are 98 discoverable URLs. Google decides which to index. Alternate contents pages point to their edition as canonical. My shelf, image wrappers, publication navigation files and licence-only sections stay out of the sitemap.

The production build generates forced 301 rules for the HTTP and HTTPS forms of profound-fudge-383fc8.netlify.app. Netlify passes the wildcard path to the custom domain and normally forwards query parameters. Keep the old hostname attached to this Netlify site. The explicit HTML paths in existing links are retained.

The normal build on Netlify deploy previews and branch deployments keeps the release gate in force. Only an explicit private review build includes review material. Nonproduction builds omit the sitemap and legacy redirects. They use both page-level noindex and Netlify X-Robots-Tag headers. Their robots.txt permits fetching so crawlers can see noindex. Indexing controls are not access controls. Never deploy the review folder publicly. The public GitHub repository is outside the website’s indexing policy.

### After an approved production deployment

1. Check that /robots.txt and /sitemap.xml return HTTP 200 from the new origin and show the custom domain.
2. Verify an old Netlify deep link such as /pages/fire-and-household.html redirects permanently to the same path. Verify the target returns HTTP 200 with its own canonical and no noindex response header. Check one XHTML section and the approved letter as well.
3. In Google Search Console select humanhistoryarchive.com and open **Sitemaps**.
4. Submit the full sitemap URL above. If Google already displays the site prefix, enter only `sitemap.xml`.
5. Check the sitemap status and use URL Inspection on a representative book and article. Investigate redirects, fetch errors or a different selected canonical before requesting further indexing.
