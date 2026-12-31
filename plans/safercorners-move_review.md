# Review: safercorners-move

## Current state

- Status: complete, accepted in round 2
- Next action: none
- Base commit: `7108295`; snapshot: `/tmp/bsc-review/safercorners-move-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `safercorners-move-1`, round 2 of at most 3
- Implementer: `bsc-safercorners` (Claude, a remote session with no pane). Reply by
  appending the round and its verdict to this file only; send no prompt to any pane.
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-31T17:55:06Z

## Handoff, round 1

- Tree: `e30dd92529a214b75c87886545f272b2ae93ed0c`
- Tier: Standard
- Intended behavior and acceptance criteria: the site moves from bikesafetyca.org to
  safercorners.org and is called Safer Corners. With `place: ca` in `site/cities.yaml`,
  every city folder and `county/`, `region/` and `state/` are under `ca/`; the home page,
  `methods/`, `how-to/`, `credits/`, the general `deck/` and the shared files stay at the
  top. `/ca/` is a 302 to `/`. No link breaks. The old name is gone from what a reader
  sees. Old addresses are forwarded by the rules `site/forwarding.py` writes, which
  `docs/guide.md` repeats.
- Changed areas and affected producers and consumers: `site/layout.py` (new: the one place
  that decides a page's path, and the step at the end of `build.build` that moves the
  folders and rewrites the links that cross), `site/forwarding.py` (new: old address to
  new, the Cloudflare rules, the old name in pages rendered before the move), `build.py`
  (`Site.place`, `Site.whole`, `check`, `private_page`, `away`), the reports' whole
  addresses (`city_report._site`), `upload.py` (the header's mark is `favicon.svg`), the
  name and address in the words, and the logo files.
- Pattern inventory: links across the line were listed from a full build of all 22 cities:
  `href`, `src` and `value` attributes, `url()`, quoted strings in scripts, and the JSON
  files. All are quoted or in `url()`, relative, with no base joined in a script.
- Verification: `make check` passes (3,797 passed, 1 skipped). A full build of the 22
  cities without `--reports`, from the commit published today: 1,098 pages, as in main's
  build, and one more file (`favicon.svg`). Forwarded, 1,097 addresses of the live
  sitemap, 749 published corner pages and 139 former file names all exist in the upload
  copy. No text file of it holds the old name but the links rule. 15,723 relative links,
  the copied maps' included, none missing. In Chrome at 1280 and 390 px: 16 pages, the
  search and a route map's pop-up, no console error or failed request, no page wider
  than the window. The crash map's page changes only by the name in its print heading
- Settled decisions (do not re-report): the layout, the name, the logo, the forwarding
  paths and 302 before 301 are the user's; the repository and package keep their names;
  `published-corners.txt` keeps its lines without `ca/`; `plans/` records are history;
  the how-to pictures with the old header are retaken later; `public` stays false.
- Known limitations and out of scope: San Francisco's hospital PDF in `output/` holds one
  link with the old address, which the forwarding covers. Nothing is redrawn. Creating
  the project, publishing and changing Cloudflare are not part of this change.

## Verdict, safercorners-move-1, round 1

- Reviewer: bsc-reviewer
- Tree: e30dd92529a214b75c87886545f272b2ae93ed0c
- SCM-01 (confirmed, blocking) — `src/bike_safety_ca/site/deck.py:938` and `src/bike_safety_ca/site/deck_both.py:151` build the addresses shown in print without the place folder. With `place: ca`, both synthetic Exampleton decks still print `safercorners.org/exampleton/crash-map.html` after the final rewrite. The page lives at `safercorners.org/ca/exampleton/crash-map.html`. The same issue affects walking and route maps and the county address at `deck.py:1095`. Print hides the clickable link and shows this plain text, which the relative link rewrite skips. Build the displayed address from the full site-relative target via the layout, including county targets. Test the printed spans in both deck variants with and without a place folder.
- Verification: 260 focused tests passed across test_site_layout, test_upload, test_site and test_share. Reproduced SCM-01 with both synthetic deck generators and the final text rewrites. I did not run a full site build or browser preview.
- Verdict: changes required

## Handoff, round 2

- Tree: `9e59437fabea6fa844026356cb43838fb7df9645`
- SCM-01, fixed: both decks take the address print shows from `Site.shown`, which asks the
  layout, for city, route, corner and county targets. Tests: the printed spans of both
  deck variants with and without a place folder, and a whole sample build with each.
- Class-level: a scan of the full build, reports included, for the site's address before
  a place's name without `ca/` (words, scripts and encoded links) found it in the decks
  alone. `build.check` now stops a build with one (`Layout.unplaced`).
- Also since round 1, checked and not changed: a local build with `--reports` puts the
  reports under `ca/<city>/report/`, their 486 links all open, and `publishable` refuses it.
- Verification: `make lint`, `make typecheck`, and tests/test_site_layout.py, test_deck.py,
  test_deck_both.py, test_site.py and test_upload.py (351 passed).

## Verdict, safercorners-move-1, round 2

- Reviewer: bsc-reviewer
- Tree: 9e59437fabea6fa844026356cb43838fb7df9645
- SCM-01 resolved. Both deck generators now use `Site.shown` with the site-relative target. Printed city and county addresses include the configured folder and retain their original paths when no folder is set. No new blocking findings.
- Verified the snapshot tree and ran the five focused test files named in the handoff. All 351 tests passed. I did not repeat the full production build or browser checks.
- Verdict: accepted
