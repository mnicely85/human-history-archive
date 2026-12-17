# The 4.9.3 publishing workflow

## What changed

The original application shell reads a generated data file. Human-editable catalogue data lives under `content/`. The build produces static pages, navigation, statistics, search summaries, chapter links and a sitemap. The seven source folders are unchanged. Generated copies receive one marked metadata block in each HTML or XHTML head. Tests compare the remaining bytes with the original files, including navigation, historical wording and artwork. Their additional edition pages are generated from the publication packages and existing chapter anchors. Stable links use `pages/<id>.html`. Renaming an ID after publication would break links.

The baseline is 102 catalogue records, eight distinct complete supplied works in eight editions, two excerpt-only library readings, 29 discovery collections and 51 timeline events. Nine reading links open books because three use the Pepys edition. Related reading results are separate from the record count. Both builds include the approved Pepys article and standalone letter. Their hubs disappear automatically when no item is eligible.

## Publication review for the two Pepys readings · 15 December 2026

The archive owner approved the editorial presentation of *The Great Fire of London* and *Samuel Pepys to Sir William Coventry*. This approval covers the two readings only. Merging and deployment require separate authorization.

- **Edition.** The [title page](pepys/7333808663684546093_4200-h-0.htm.xhtml) credits Samuel Pepys, transcriber Mynors Bright, Lord Braybrooke’s notes and editor Henry B. Wheatley. George Bell & Sons published the London edition in 1893. David Widger produced [Project Gutenberg eBook 4200](https://www.gutenberg.org/ebooks/4200), updated 27 January 2021.
- **Text.** All eight passages match the cited [September 1666 entries](pepys/7333808663684546093_4200-h-27.htm.xhtml#pgepubid00086) for 2–4 September after whitespace normalization. The full quoted letter matches the editorial note on 4 September, including “S. P.”, the recipient and date. The note describes a copy in Pepys’s hand. The archive has not inspected the manuscripts. The diary edition has omissions and the selections also mark editorial cuts.
- **Cross-check.** The live Gutenberg catalogue was inaccessible during review. Archived digital texts of [4200](https://github.com/GITenberg/The-Diary-of-Samuel-Pepys---Complete_4200/blob/68fcf49f70ee793b989a6fd0464264d55beb4451/4200-0.txt) and [4171](https://github.com/GITenberg/Diary-of-Samuel-Pepys---Complete-1666-N.S._4171/blob/261576b521f568359a48fc6f3fb1a34fdd83d1d6/4171.txt) agree on the wording after normalizing whitespace, quotation marks, apostrophes and dashes. Both reproduce the edited text. The readings retain the supplied edition’s punctuation.
- **Scope.** The supplied [rights statement](pepys/content.opf) identifies the edition as public domain in the US. The 1893 publication date supports that determination. No new images or translations are included. This review covers free US distribution. Check local law elsewhere and revisit the licence before charging for access.
- **Redistribution.** The readings retain the Gutenberg attribution. Following [§§1.E.1–1.E.7 of the supplied licence](pepys/7333808663684546093_4200-h-42.htm.xhtml#pg-footer-heading), each page provides the required notice, the full licence and a link to the free source eBook. For this edition the build reads the notice and terms directly from the footer identified by `licensePath` and uses `sourceCredit` from `editions.json`. Check the footer format and terms separately before reusing this approach for another edition.

## Editorial process

1. Select a subject. Track coverage across locations, language, century, occupation and whose experience is represented. Prioritize gaps and voices within the communities described. Consider consent, culturally sensitive restrictions and potential harm before copying testimony.
2. Record the holding institution, item URL, identifiers, dates, language, exact edition, translator, editors, known omissions and any contrary evidence. Keep unsupported fields null. Never infer a document's location from the institution holding it.
3. Check text, images, annotations and translations separately. Keep evidence for licence, permission, country, commercial reuse, attribution and downstream obligations. A public-domain original says nothing by itself about a new translation. If access, rights or consent are uncertain, keep the item outside the public repo and flag it for review.
4. Stage the material locally. Compare each imported section with its source. Verify names, printed dates, quoted words, paragraph boundaries, footnote targets and image references. Distinguish eyewitness evidence, reported speech, editorial notes, interpretation and uncertainty.
5. Build the private preview, inspect links and read on a phone. Run the regression checks below. Resolve errors before review. Never use the build to assign approval.
6. Get explicit approval for the exact revision. An editor must record the actual approver in `approvedBy`, the real publication date in `published`, the last change in `revised` and set `status` to `approved`. Dates use YYYY-MM-DD. Recheck links and rights after revisions. For a linked article and document, approve both or remove the link to the pending item before release.
7. Run the production build and compare it with the preview. Review the PR with the owner. A successful build is not permission to merge or deploy.

### Release rules

| Status | Review build | Normal build |
|---|---|---|
| draft | Excluded | Excluded |
| review | Included only after recorded rights checks and validation | Excluded |
| approved | Included | Included after required sign-off and date checks |

These rules apply to new articles, standalone documents and imports. An unverified image blocks inclusion even in review. A new entry in the established catalogue, legacy edition, anniversary, reading or event lists needs an approval name, source URL and explicit rights check. The baseline IDs and inherited coordinates in `legacy-ids.json` protect the previous collection. Do not add new IDs to this file to bypass the checks. It is not a rights certificate. Any change to legacy content still requires editorial review.

## Data and identifiers

- `records.json` preserves the catalogue's IDs, metadata, institutional URLs, evidence and rights notes. `readings.json` maps record IDs to on-site readings, editions and selected deep links. Keep the historic record IDs and routes.
- `authors.json`, `works.json` and `editions.json` describe the inherited collection. A work is the intellectual work. An edition identifies a particular digital text. Unknown original titles and original publication dates are null. The legacy edition date refers to the Gutenberg digital release. Chapter IDs and contents are derived from the OPF spine and original contents links. The spine may include image-only wrappers. The web contents offer 393 links across the seven editions.
- `periods.json` defines the labels and year bounds. `places.json` stores regional labels, the linked record, latitude, longitude and evidence. Enter a supporting URL for a new point or leave both coordinates null. Unplaced records still appear in search. A location has its own ID, for example `place-e004`.
- `events.json` holds ordered years, labels and record and location IDs. Use negative years for BCE, never zero. `anniversaries.json` links verified MM-DD dates to events. The validator accepts February 29. `collections.json` holds reusable subject IDs. Articles and documents can reference several subjects, events and places.
- `pages/data.js` contains only the discovery data needed on the homepage. The generator also writes `pages/statistics.json`, `pages/search.json`, `pages/chapters.json`, unique titles and descriptions, Open Graph metadata, JSON-LD and `sitemap.xml`. Search currently matches catalogue metadata, embedded excerpts and publication summaries. A chapter-level full-text index remains future work. The permanent HTTPS origin is defined once in tools/seo.py. The former ARCHIVE_URL variable no longer overrides it.

## Add an article or a document

Copy the shape of `content/articles/fire-and-household.json` or `content/documents/pepys-to-coventry.json` with a new lowercase hyphenated ID and matching filename. Begin with draft status, no publication date, no `approvedBy` and `rightsChecked` false. Use the subject, event and place IDs above. `books` references edition IDs. `related` references other items. Links back from referenced editions are generated automatically. A location without coordinates produces no false map link.

Give each source an ID in `citations.json`. A local citation names its edition, chapter path and optional fragment, a unique opening `locator` and optional exclusive `end` text. A supporting reference can instead use an institution link in `source` and a full `label`. Preserve precise edition and page information where available. Direct quotations require a local source range. Automated comparison collapses whitespace only.

**First-person selections** use `format: "first-person"`. Supply each section's date heading and citation. A passage is an array of consecutive paragraphs whose joined text must match the source. Gaps between passages get […] automatically. Set `cutAfter` if the end of an entry was omitted. Check the chronology and all editorial breaks by hand. The example uses eight extracts totalling 1,163 words from 2–4 September 1666. A short note identifies added paragraph breaks. The letter comes from an editorial insertion in the 4 September entry, not continuous diary narration.

**Original essays** omit the format and use sections such as the following shape. Replace every placeholder with reviewed original text or a verified quotation. Never pass an invented sentence off as eyewitness evidence.

```json
{
  "heading": "<editorial heading>",
  "paragraphs": ["<original historical context>", "<clearly identified interpretation>"],
  "citation": "<source-id>",
  "quote": "<optional exact passage from the linked local source>"
}
```

Add an introduction, subtitle, byline, optional credit and optional `organization: true` for institutional authors. The generator estimates reading time at 200 words per minute. Use `featuredImage`, section `image` or `images` for approved image IDs. A standalone document has a type, author, description and text, without requiring a parent book. Its first local citation, where present, must contain its transcription. External-only sources require manual collation.

## Import books

The optional staging tool uses lxml. It does not fetch remote assets. Put a legally obtained EPUB, HTML with adjacent raster assets or plain-text file outside the web root. Use a new temporary folder name for every run.

```sh
python3 -m pip install lxml
python3 tools/import_book.py /path/to/source.epub /tmp/edition-slug
```

Use `--encoding` if the verified source encoding differs from UTF-8. The importer stores a source SHA-256, detected metadata, chapters, source navigation where present, internal note links and local raster images. It never approves an import. Inspect the staged `book.json` and image files locally before putting a cleared bundle under `content/imports/<edition-slug>/`. Keep the original file in a separate preservation store.

Fill all required fields. Use an independent edition ID for each edition and reuse the same `work` ID across editions of one work. Record the original title, date, language, contributor roles, geographic regions, type and edition-specific date when known. Distinguish `original` (complete original work), `supplied` (complete supplied edition), `abridged` and `excerpt`. Record omissions in `note`. Only the first two contribute to the distinct complete-work count. A draft with uncertain dates should stay in staging. An eligible import creates an edition page with contents, text, notes and links and adds a library entry. The seven existing books keep their original separate chapter files.

This is a conservative importer. Plain text recognizes English Chapter, Book and Part headings with numbers or Roman numerals. Notes remain in place. HTML and EPUB preserve allowed semantic markup and internal notes but discard presentation styles. Unsupported active elements, unresolved internal links, unsupported image formats and EPUBs over 256 MiB expanded require manual preparation. Complex layouts, DRM, OCR, translations, note classification and completeness require human review. New imports are single reading pages with internal chapter links. Very large editions may need further pagination before approval.

## Images

For new use, create an entry in `illustrations.json`, with a unique ID, category, title, creator and date if known, institution, source URL, rights, jurisdiction, historical description, caption and alt text. Place the reviewed JPG, PNG, GIF or WebP under `content/images/` with a unique basename matching `file`. For imported images complete the same metadata in the bundle. Set `rightsChecked` and `status: "approved"` only after checking the individual item. The edition manifest alone does not settle the rights of every illustration. The seven inherited lead-image records remain legacy-only. Existing illustrations are preserved. No new historical illustration has been authenticated or added to the example.

## Validation and remaining review

Run from a full checkout containing the original baseline commit. The test suite uses Playwright Chromium and lxml. In a fresh virtual environment install them with `python3 -m pip install playwright lxml` and `python3 -m playwright install chromium`. Run `sh tools/check.sh`. It builds both variants, exercises the existing tests, checks the seven repackaged editions and tests review exclusions and a simulated book approval on temporary fixtures. It also checks focus, headings, text alternatives, navigation and viewport overflow. This is not an accessibility certification or real-device Safari suite.

Content checks cannot establish legal clearance, author identity, historical truth or catalogue coverage.

The two John Boston records remain flagged. Event-specific periods resolve the Babur and Nanjing start-date warnings. See [the release review](RELEASE-4.9.3.md) for remaining limitations and the private preview inventory.

## Chesney reading text, 16 December 2026

Open `/pages/chesney-1921.html#part-5` on the public site. The text covers Part I of the 1921 edition, printed pages 1–56 (PDF pages 21–76). The page picker and the small numbers within paragraphs connect the reading to the corresponding scans. Return links lead back to the printed page in the text. The other sections, the editor’s footnotes and the unaltered full PDF remain available. The introduction, additional notes, appendixes and index are separate from Chesney’s narrative.

The editable transcription is `content/imports/chesney-1921/journal.json`. Each entry records the printed page, whether its first paragraph continues from the preceding page, and the paragraphs. A word split across a page boundary is completed on its opening page. The build generates both HTML and a credited plain-text file at `/pages/chesney-1921/journal.txt`. The scan staging script copies the independently edited text alongside the scans. It does not generate fresh reading text.

This is a machine-assisted transcription. The PDF text layer was separated by type size and position, compared with a second OCR pass, and spot-checked against printed pages. The reading version omits running heads, footnote numbers and the editor’s footnotes. It normalizes ordinary spacing, line-end hyphenation, quotation marks and superscript abbreviations. Bracketed material in the 1921 narrative is retained. Some historical spelling and punctuation look unusual in print. Verify quotations, dates, amounts, ranks and names against the scans. The text has not received a complete independent line-by-line proofread or comparison with Chesney’s manuscript.

Run `sh tools/check.sh` for the release gates, text and download comparison, all 56 text-to-scan mappings, navigation and layout checks. The archive owner approved publication of this edition and the Pepys reading layout on 16 December 2026. Other editions under review remain excluded.

## Reading layouts for Chesney and Pepys

Chesney’s on-screen text has 90 optional reading breaks. The checkbox above the text switches them off to restore the transcription’s paragraph layout. The breaks are editorial choices stored by printed page and opening phrase in `content/imports/chesney-1921/reading-breaks.json`. Each phrase must occur exactly once on its page. After correcting the transcription, check the affected breaks in the preview against the scans. The layout does not change the source text, punctuation, plain-text download or scan links. At desktop widths of 72 rem and above, the printed page numbers move to the left margin.

The Pepys reader uses the Gutenberg 4200 edition’s bracketed note blocks and dash-delimited annotations. It handles mixed passages separately, including the Pall Mall note that shares a block with the rest of Pepys’s entry. Plain bracketed words and uncertain editorial additions remain in the text. Numbering starts again in each file. Press a number to read the note, then choose **Return to diary** or press Escape. The browser shows the original notes inline when printing, when JavaScript is disabled or when native dialogs are unavailable. This is a presentation change to the hosted diary. The two standalone Pepys readings are unchanged.

Run `python3 -B tests/reader.py` after building the preview. The tests compare each Pepys file’s text before and after formatting, including all notes, ignoring whitespace. They also exercise the note dialog, focus return, journal layout switch, page links and reading widths on phone and PC sizes. Inspect September 1666 in the [diary](pepys/7333808663684546093_4200-h-27.htm.xhtml) and compare with the opening journal pages using the same Aa settings. Previously saved progress uses a percentage of page height, so the new spacing can shift the exact line restored.

## Four illustrated editions for review

Open `/pages/new-readings.html` after running `python3 -B tools/build.py --preview`. The four books, four readings, their images and this index stay out of the public build. Each reading links to its starting paragraph. Selecting an excerpt at the top of a book opens the separate short reading.

| Gutenberg number | Supplied edition | Selected passage | Words | Images |
| --- | --- | --- | ---: | ---: |
| 41218 | Evelyn, Diary, Volume I (1901) | Naples and Mount Vesuvius, February 1645 | 1,153 | 4 |
| 8901 | Byron, Letters and Journals, Volume I (1898) | Letter 128, Gibraltar, August 1809 | 1,627 | 19 |
| 4361 | Sherman, Memoirs, both volumes (1889) | Volume I, Chapter II, California gold fields | 1,628 | 23 |
| 57306 | Pryor, My Day (1909) | Chapter XXI, Petersburg | 1,434 | 17 |

The dates are from the supplied title or copyright pages. Each book also records the Gutenberg release date. The two standalone first volumes do not count toward the complete-work goal. The books retain the supplied readings, editorial notes and licence, including the plates after the Sherman licence. The Byron EPUB divides sentences into many adjacent blocks. These have been grouped as paragraphs, retaining the inline words in order. The short letter omits editorial reference numbers. The other selections retain continuous prose. The archive supplies the headings, introductory text and additional paragraph breaks. Original spelling and punctuation follow the digital editions. Manuscript accuracy remains unverified.

The EPUB metadata identifies the editions as public domain in the United States. Image counts include Greek text facsimiles, maps, signatures and small typographical graphics. Each image is stored once with its source filename and SHA-256 digest in the filename. The four separate cover files are withheld because their provenance was not established. Book images are still under review. Publication requires checking and approving the associated images and book and excerpt records. Preserve the Gutenberg notices and licences. Recheck trademark terms before charging for access or distributing copies commercially, and check rights outside the US. No Fordham translation was imported.

To compare the four imports with the source EPUBs, run `python3 -B tools/verify_epubs.py /path/to/uploads --editions 57306 8901 4361 41218`. The command checks the archive hashes, ordered spine, text after normalizing whitespace, rights metadata and retained image bytes. Run `sh tools/check.sh` to exercise the release gates, excerpt validation, browser navigation and responsive layouts.
