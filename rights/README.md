# Phase 2 · Illustrated library and image decisions

Private development branch based on `a87f8f6`. The release candidate uses the same 102 catalogue records, 20 Short Reads, one document, 10 complete works and two individual volumes. The Books page shows full catalogue titles beside original bindings. The shorter titles and Roman numerals on the covers belong to this archive. The Roman numerals identify the digital editions. Historical book text, OPFs, original media, transcriptions and supplied packages remain in their source locations.

## Release decisions

- [phase1.csv](phase1.csv) is the historical inventory from the Phase 1 audit at `f0833b6`. Its exposure, finding, references and next steps describe the original review. Use the generated Phase 2 register for current decisions. A row describes one source file in one edition. A hash identifies bytes, so related images can still represent the same artwork.
- Withhold 19 of the 390 previous public raster files. Replace six digital covers in Caesar, Douglass, Franklin, Grant, Pepys and Seacole. Omit three binding photographs and two publisher devices. Typeset six Franklin braces. Keep the 52 existing Grant and Sherman illustration destinations, replacing two graphical controls with text. The Cloudflare build includes temporary redirects for the 19 old asset paths. Validate those on Cloudflare after an authorized release. A local static server ignores redirect configuration.
- Retain the hotel illustration in Seacole with the printed caption. Nine catalogue readings now show archive covers. The two excerpt portraits link to their original book locations. These changes limit standalone reuse. Existing historical images still need individual review before any expanded use.
- The 371 retained raster files include 182 Chesney facsimiles. The 12 original SVG bindings are separate. The site icon and objects embedded in the source PDF are outside these counts. There are 384 withheld entries covering 381 unique hashes. Three divider images occur in both Polo volumes.
- All nine Northup files remain withheld. [Northup review](northup.json) records the imprint, plate list, variant captions, separate score and cover dedication. The supplied package hash and all image hashes match. Independent print and reproduction checks are outstanding. The external verification attempts returned HTTP 403. No external permission is inferred.
- The original E010 quotation remains in the source repository. Its catalogue route now gives a source link while the edition and distribution terms are unverified. The separate brief-quotation count falls from two to one. X005 matches the licensed source selection in *Orders after dark*. The build suppresses it if the supporting reading is unavailable.
- Keep the supplied Gutenberg notices and full terms. The seven legacy books now also display the edition-specific §1.E.1 notice, a local licence link and a free source link on each landing page, contents page and XHTML file. This can repeat a notice in the original text. The four newer imports retain their opening notices and full licences. The existing Short Reads and Pepys letter keep their notices where applicable.
- These checks support free reading only. They grant no new commercial permissions. Before ads or sponsorships, check the applicable [Gutenberg licence and trademark conditions](https://www.gutenberg.org/policy/license.html), particularly §1.E and §1.F, each retained image, the specific release format and relevant jurisdictions. A US public-domain text determination does not settle later contributions. Continue to withhold restricted translations.

## Reproduce

Run from the repository root. The following commands build local files only.

```sh
sh tools/check.sh
python3 -B tools/cloudflare.py
python3 -B tools/coverage.py
python3 -B tools/image_register.py --northup /path/to/pg45631-images-3.epub
```

Omit the last command's optional argument to generate reports without rechecking the external package. Keep `permissions.csv`, `phase2-images.csv` and `phase2-images.html` private. The HTML report expects the permissions file beside it under the name `phase2-permissions.csv` and the standalone approval-only preview under `phase-2/`. The Cloudflare trial build excludes unapproved editions and the sitemap and requests no indexing. Never deploy the editorial `preview/` tree.

The builder verifies supported standalone raster paths and hashes against the inventory, rejects held hashes, and checks SVGs against their source. A new image requires evidence, a deliberate register and build-policy update, and regression coverage. Preserve the historical baseline when adding further decisions. The gate does not inspect imagery inside arbitrary documents or clear third-party rights.

## Verification

62 automated tests passed, including the production and trial build checks and six image and library tests. Chromium reported zero layout failures across 204 approved and 211 editorial pages at 320, 390 and 1280 pixels (1,245 checks). Manual browser automation also exercised the private report, filtering, the library and keyboard activation of both full-size controls at 390 and 1280 pixels. These were emulated viewports. Physical iPhone Safari, remote availability and deployed redirects remain unverified.
