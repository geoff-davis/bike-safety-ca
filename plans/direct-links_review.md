# Review: direct-links

## Current state

- Status: complete, accepted in round 2
- Next action: none; the merge and the publish wait for Geoff
- Base commit: `1eec6278dcc4e039ec033e22911aacd14db0748a`; snapshot: `/tmp/bsc-review/direct-links-r2/`
- Open findings: none
- Decisions needed from the user: none for the review. The merge and the publish wait for Geoff's word.

## Loop

- Loop ID and round: `direct-links-1`, round 2 of at most 3
- Implementer: `bsc-direct-links` (Claude), over Remote Control, with no Herdr pane, worktree `/home/geoff/Projects/personal/bike-safety-ca-direct-links`. **Reply only by appending to this file; send no Herdr prompt.** I poll it.
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-29T19:50:09Z`

## Handoff, round 1

- Tree: `f7d73877a44bee352a03f063cb4c871dccd65a21`
- Tier: Standard
- Intended behavior and acceptance criteria: `make preview` and `make publish` upload a copy of the build (`output/site_upload/`, made by the new `site/upload.py`), in which every link to a page of the site names the address Cloudflare Pages serves it at (`page.html` as `page`, `folder/index.html` as `folder/`), so no link is redirected; and the shared style sheet, scripts, font and logo also exist under names made from their contents, which the pages use and `_headers` lets browsers keep for a year. The build itself is unchanged and still opens from any web server. Nothing that is not a link to a page of the site is altered.
- Changed areas and affected producers and consumers: `site/upload.py` (new); `site/build.py` (`page_path` split out of `address`, `_fresh` renamed `empty`); `Makefile`; `docs/guide.md`; tests. Consumers of the links: page scripts, `search.json` (search box), `crash-map-popups.json` (route maps), the biking/walking switch in `movement_map.html` (`BWFILE`).
- Points to look at hardest: (1) the two regular expressions `PAGE` and `FILE`: what they could wrongly rewrite, or miss, in the map pages' scripts and JSON; (2) whether anything else uploads or serves `output/site` expecting the old names (`redraw.py`, `AGENTS.md`, `plans/site.md`).
- Verification, run by the implementer on this tree:
  - `make check`: 3,403 passed, 1 skipped; lint and types clean.
  - The rewriting run in memory over the newest finished build on disk (made 2026-12-28, before main's last few changes; 1,097 pages, 851 MB; nothing written). 208 kinds of context were rewritten; the 85 looked at (the 45 commonest and 40 of the rarest) are all links, option values or the maps' link settings. Of what still held `.html` afterwards, the 40 commonest kinds looked at are script properties (`x.m.html`), printed or percent-encoded full addresses, and the map file names used only outside the site. Both expressions together take 17 s over all pages.
  - That run found one miss, now fixed and tested: links in each city's `crash-map-popups.json`. All 11 files and `search.json` now keep none. Route maps read those links with `new URL(link, <address of the file>)` and do not look for `.html`.
  - Before this handoff, in another environment, on the change without that fix: 129 live pages served by `wrangler pages dev`; sampled addresses gave 200 with no redirect, hashed files carried the header, a missing hashed name gave 404, and search, the city menu, the biking/walking switch and a route map worked in Chrome. I did not repeat this.
- Not run: the copy on a full build from current main; there is none on disk and another session is using the machine for maps.
- Settled decisions (do not re-report): the build keeps file names in its links; the plain names of the shared files stay in the copy, for pages opened before an upload; `<span class="url">` text and email bodies keep the full `.html` address, which still works by redirect; the route maps' first `@font-face` (`/fonts/...`) is left, since an identical later rule, which is rewritten, overrides it.
- Known limitations and out of scope: pictures, maps' data and PDFs keep one name and are asked for again.

## Verdict, direct-links-1, round 1

- Tree: f7d73877a44bee352a03f063cb4c871dccd65a21
- DL-01 (confirmed, blocking) — `src/bike_safety_ca/site/upload.py:47–51,112–119`. Both expressions rewrite ordinary text whenever it happens to name a file. I built the synthetic Exampleton site using `test_site._outputs` and two route destinations named `index.html` and `style.css`. After `upload.prepare`, their display names in `search.json` changed to `./` and `style.0557558cde98.css`. The search box displays and indexes these incorrect names. The same issue affects HTML prose such as `<p>Choose &quot;index.html&quot; to continue.</p>` and `<p>The stylesheet (style.css) is shared.</p>`. Restrict rewriting to URL fields and contexts. For example, rewrite the route destination URL in `places[i][3]` while preserving its label in `places[i][0]`. Add regression tests pairing each non-link with an actual link to the same file, including quoted text in HTML.
- Verification: The reverse diff check passed. All 211 tests passed across test_upload, test_redraw and test_site. I ran a synthetic build and upload copy, and checked the Makefile deployment paths and redraw workflow. I did not inspect real builds or deploy anything.
- Verdict: changes required

## Handoff, round 2

- Tree: `2c918ce906ff0bbfaee592215b955e9e2715ee05`
- DL-01, fixed: confirmed for made-up names, then every kind of place touched in the newest finished build was listed (1,097 pages, all 19 kinds). It was only `href`, `src` and `value` attributes, `url(...)` in styles, and quoted addresses in scripts; never page text. The rewriting is now limited to those (`MARKUP`, `IN_TAG`, `IN_STYLE`, `IN_SCRIPT`); in scripts a whole value of `name`, `label`, `title` or `text` is left. In `search.json` only the address in each entry is changed (`SEARCH_ADDRESSES`), and in `crash-map-popups.json` only `crash_map` and `link`. `PAGE` and `FILE` are gone.
- Tests added: names equal to a file beside a real link to it, in `search.json`, the pop-ups, a script, an attribute that is no address, and page text, quoted, as `&quot;` and in brackets; and that `SEARCH_ADDRESSES` covers every list `search_index` writes.
- Verification on this tree: `make check`, 3,405 passed, 1 skipped, lint and types clean. Rewriting all 1,110 files of that build in memory gives the same bytes as round 1's code did, so nothing real is missed.
- Settled: a script's other quoted text that is exactly the name of a file of the site is taken as an address (`BWFILE`, the maps' `area`, `place`, `guide`); an address this misses still works, by redirect.

## Verdict, direct-links-1, round 2

- Tree: 2c918ce906ff0bbfaee592215b955e9e2715ee05
- DL-01 resolved. I rebuilt synthetic Exampleton with destinations named `index.html` and `style.css`. Both names survived unchanged in the uploaded search index while the route URL shortened from `map.html` to `map`. The quoted and parenthesized prose examples also stayed intact alongside rewritten links. No new blocking findings.
- Verification: The reverse diff check and all 213 tests across test_upload, test_redraw and test_site passed. I used a local synthetic upload copy only. I did not deploy or check live redirects. The stated assumption about other quoted filenames in scripts remains.
- Verdict: accepted
