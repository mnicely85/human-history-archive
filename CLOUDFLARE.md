# Cloudflare hosting trial

The site remains on Netlify until a separate cutover. This branch defines a static Worker named `human-history-archive`. Its only asset directory is `cloudflare-dist/`. The existing Netlify command and directory stay unchanged.

## First test

Connect only the archive repository in Workers & Pages. Select `migration/cloudflare-hosting` as the branch for the test Worker. Leave other branch builds disabled. Use the repository root and leave the build command blank. The deploy command `npx wrangler deploy` runs the Python builder declared in `wrangler.jsonc`. Use a workers.dev URL only during testing. Never upload the repo root, the private editorial preview or the Netlify output to this Worker.

A workers.dev URL can be visited by anyone who knows it. Only approved public content is included. Wrangler now generates the permanent domain’s metadata and sitemap. A host-specific noindex header excludes human-history-archive.dnicely85.workers.dev from indexing. Keep preview URLs disabled. The standalone Python command without --production still creates an unindexed trial without a sitemap. Cloudflare's automatic HTML extension redirects are disabled. Internal rewrites serve the homepage and book directory indexes. Missing files should return HTTP 404.

## Local verification

- Run `python3 tests/cloudflare.py` to check both build modes against the normal release output, including search metadata. This needs the same Python test dependencies as the domain tests.
- Run `npx wrangler deploy --dry-run` to validate the configuration without uploading.
- Run `npx wrangler dev --local` for an HTTP check. Exercise the homepage, a Pepys reading, a book section, search, timeline and map. Check that unapproved material and the staging sitemap return 404.

## After the trial

Before cutover, verify the test hostname and confirm the account has no conflicting routes. Save the existing DNS records and keep the Netlify site, its domain mapping, and its old-address redirects available for rollback. Confirm which DNS records serve the apex and www. Preserve unrelated records, including Search Console verification and mail.

Only after owner approval, connect the custom domain in the dashboard. The current apex CNAME can conflict with a Worker Custom Domain. Retain its target apex-loadbalancer.netlify.com (DNS only, TTL Auto) for rollback. Leave www pointing to profound-fudge-383fc8.netlify.app until the apex works. Keep the Google verification TXT. After verification, configure www to redirect to the apex preserving path and query, then retire the workers.dev alias in Wrangler. Avoid triggering duplicate production deploys from GitHub. Check the live sitemap, canonical links, original book paths, old Netlify redirects and absence of staging noindex headers on public pages. Restore the previous DNS and routing if any critical checks fail.
