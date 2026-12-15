# The Human History Archive · 4.9.3

See [the release review](RELEASE-4.9.3.md) for iPhone testing, source checks and pending additions.
*History, told by those who lived it.*

The site is static. It needs no accounts, tracking, advertising, paid service, application server or database. **Build before serving.** The root contains editorial sources and templates, including some public-repository review material. Never use the repository root as a public web directory.

## For editors using an iPhone

1. Open the private preview link in Safari while signed in to the account that owns this cloud environment.
2. Tap **Menu → Articles**. Choose **The Great Fire of London**. Look for eight passages from Pepys and the visible omission marks.
3. Near the end, tap **Read the diary in this edition** to compare the text. Under **Explore further**, try the letter, book, timeline and map.
4. To request a change, send the title and the part you want changed in the chat. No editing or terminal is required on the phone.

A review copy is not an approved publication. The private link needs the cloud server to remain available. The GitHub repository itself is public. Never commit restricted, confidential or uncleared source material there.

## For developers

Use Python 3.11+ with UTF-8. From the repository root, run the following commands for a local review.

```sh
python3 tools/build.py --preview
python3 -m http.server 3000 --bind 127.0.0.1 --directory preview
```

For an authenticated Cloud preview, use the environment's HTTP port and bind the server to 0.0.0.0. For a local release check run `python3 tools/build.py` and serve `dist/`. Both directories are disposable build output. A normal build uses only the Python standard library. Netlify configuration selects the normal build and publishes only `dist/` after an authorized deployment. Check the Netlify settings and build logs before approving a production release. Never point Netlify at `preview/`.

See [PUBLISHING.md](PUBLISHING.md) for the editorial workflow, data formats, import instructions, limitations and checks. [STABILIZATION.md](STABILIZATION.md) describes version 4.9.1 and its earlier preview process.
