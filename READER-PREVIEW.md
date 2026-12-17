# Reader-first preview

A private experiment based on the published Cloudflare branch at `4b23eee`. No changes to domain configuration, rights decisions, historical wording, source images or ads. Phase 2 is separate.

## Try the reading path

1. Open the homepage. Tap anywhere on **Born a freeman**. Its seven-minute label comes from the existing reading record.
2. Check Northup’s byline, the opening paragraph and the single-tap sources link. The full Gutenberg notice stays visible at the opening. On wide displays it sits in the margin. On phones it precedes the passage.
3. After the last paragraph, select **Read another account** to open Frederick Douglass’s *Learning to read*. **Continue in the book** then opens the relevant chapter in the local edition. This is a source locator, which can include the portion already read. It does not guarantee the exact next sentence.
4. Try **Explore → Search the archive**, enter “Roman” and submit. Five records should appear at the results. The same menu contains Documents, the world map, timeline, historical eras, daily reading, catalogue readings and About.
5. Try **My Shelf** after bookmarking a passage. This preview uses separate browser storage for shelf entries. It does not sync back to the live site.

The daily feature uses the reader’s calendar date. An indexed anniversary retains its dated entry. Otherwise a different approved Short Read rotates daily, without implying the event occurred on that date. The catalogue’s existing hash routes are retained. The web build inserts marked, removable menu markup around the supplied editions without altering the source folders.

## Rights and attribution findings before advertising

The checks cover source notices and navigation, without granting new commercial permissions or making a legal determination. Use the [Project Gutenberg licence](https://www.gutenberg.org/policy/license.html) and the terms supplied with each work. Sections 1.E.1 and 1.E.4–1.E.6 address prominence, access to complete terms, partial copies, alternate formats and original-format access. Sections 1.E.7–1.E.9 address fees and other distribution terms. Keep free access. Confirm trademark and advertising treatment separately before monetization.

| Material | Finding |
|---|---|
| 20 Short Reads and the Coventry letter | Compared all selection paragraphs and the letter with the prior production build. All 19 Gutenberg Short Reads and the letter retain the exact previous opening notices and full licence text. The Chesney reading uses the separately attributed 1921 edition. |
| Next readings | 14 of these 21 pages link to a local source location. The other seven offer a local reading first and label the external Gutenberg destination. Six underlying editions, including Northup, remain in review. The nursing diary uses a separately verified external source. |
| 4 newer Gutenberg books | The built books include their opening notices, links to full licences and the licence text. |
| 7 older Gutenberg editions | Each has a licence file within the reading sequence and a link from the book page. The original opening and licence are separated across files. A visitor entering an individual chapter can miss them. Check chapter-level notice prominence and immediate access, alternate format terms and branding before introducing ads. |
| Two legacy catalogue quotations | E010 and X005 link to Gutenberg. The catalogue quotation view does not reproduce the complete standalone notice. Verify those distinct uses separately, particularly E010. Approval of a longer Short Read does not extend automatically to other uses. |
| Images | Matched all 390 public raster files by path and SHA-256 against the Phase 1 register. Unresolved Phase 1 concerns remain open. The preview introduces no new historical images. |

The pre-existing possible duplicate warning for C005 and C011 remains unresolved. Neither record was changed.

## Build and verification

Run `python3 -B tools/cloudflare.py` without production flags to create the noindex, approved-content-only folder `cloudflare-dist`. Serve just this folder in an authenticated environment. The broader editorial build from `tools/build.py --preview` includes review copies and is unsuitable for this experiment. No deployment is needed.

Run `sh tools/check.sh` with the repository’s existing test dependencies. The additional `tests/first_look.py` covers the feature, the two daily states, source and continuation access, the Roman query, closed-menu keyboard handling, all primary menus, and verbatim selections. The mobile checks use Chromium touch emulation. Real iOS Safari remains a user acceptance check.
