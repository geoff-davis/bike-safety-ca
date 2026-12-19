# Review: kept-corners

The implementer and reviewer take turns appending; neither rewrites the other's
text.

## Current state

- Status: complete (accepted in round 2)
- Next action: commit and open the pull request; no merge or publish until Geoff says
- Base commit: `8b8df8bdc8d8eddba31c61964a71fd5d6db566d3` (origin/main); snapshot: `/tmp/bsc-review/kept-corners-r2/`
- Open findings: none (KC-01, KC-02 fixed and accepted in round 2)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `kept-corners-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-kept-corners`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-19T05:02Z`

## Handoff, round 1

- Tree: `c770580dfbc9db1bd40be94a1e4bd8342d937107`
- Tier: Standard
- Intended behavior and acceptance criteria:
  - Corner pages (`<city>/corner/<streets>/`) follow each city's lists, so a
    ranking change (#445) drops pages that were published and may have been
    shared. After this change, every address in the committed list
    `site/published-corners.txt` keeps a page.
  - The list holds paths only (`<city>/corner/<slug>`, one a line, `#` notes),
    no crash data. It is the 196 corner addresses of the build published
    2026-12-18. Read by `build.load` into `Site.published`
    (`build.published_corners`, which rejects a line that is not a corner
    address).
  - `corner_pages.kept`: for each published address of the city that no listed
    corner has, find the corner in the city's ranking by the address `listed`
    would give it (`_slugs`: streets, plus the place tag where `_shared` says
    the streets are shared; in-city corners first). If that corner is on a
    list under another address, its listed page is shown at the old address
    too. Otherwise it gets a kept page. An address the ranking cannot find
    raises `ValueError`: the build stops rather than drop a published page.
  - `corner_pages.kept_page`: heading, a plain note that the intersection is no
    longer on the city's lists (neither risky nor more crashes than similar
    intersections) and why the page stays, the change note (`noted` /
    `watching`, as `listed` gives them), the reporting caution, an "Open on the
    crash map" button at the corner's place (`#lat,lon,18`, no pin since it is
    on no list), the crash history (`corner_history.section`), and the TIMS
    and CCRS credit. No rank, no model words, no certainty wording ("chance",
    "too few to be sure"). Not linked from the city page.
- Changed areas and affected producers and consumers:
  - `src/bike_safety_ca/site/build.py`: `PUBLISHED_CORNERS`, `Site.published`,
    `published_corners`, `load`. (`PUBLISHED` was already taken by the
    renamed-files table, hence the longer name.)
  - `src/bike_safety_ca/site/corner_pages.py`: `_slugs`, `kept`, `kept_page`,
    `pages`. `listed`, `href`, `link`, `weak_pages` are unchanged, so city
    pages, search and the decks see no change.
  - `site/published-corners.txt`: new.
  - `tests/test_site.py`: four new tests.
- Pattern inventory: corner pages are written only by `corner_pages.pages`
  (one caller, `build.build`). #442 kept weak corners' pages by recomputing the
  old cut (`_paged_before`); that cannot work across a model change (the old
  ranking is gone), hence the committed list.
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` | staged tree above | lint, types pass; 2227 passed | slow tests deselected | implementer |
  | site build from PR #448's `cities.yaml` (`origin/spread-pointer`), into `output/site_main_2026-12-19-kept` | staged tree minus the in-city-first ordering in `_slugs` (re-probed after: same 46) | built, link check passed; 240 corner pages = 194 of #448's build + 46 kept; all 196 live addresses present; no other HTML differs from #448's build (search.json differs only in street order, sitemap by the new pages) | none | implementer |
  | screenshot of a kept page (Oakland, one with a change note) at 390 px, `build.thumbnail` | same | note, change note, button, timeline, credit all read well, nothing cut off | print preview and shared-link checks not done: not the map page | implementer |

- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | published address on no list gets the kept page | `test_a_published_corner_page_is_kept_when_its_corner_leaves_the_lists` | caught | also checks the change note, map link, credit, no rank/certainty words, not linked from the city page |
  | published address still listed: usual page, not kept | same test (Elm Street) | caught | |
  | address the ranking cannot find stops the build | `test_a_published_corner_page_the_ranking_cannot_find_stops_the_build` | caught | |
  | list file parsing: none without file, notes, bad lines | `test_published_corner_addresses_are_read_one_a_line` | caught | |
  | address now listed under another slug shows that corner's page | `test_a_published_address_now_listed_under_another_shows_that_corners_page` | caught | mocks `_slugs` |
  | in-city corner first in `_slugs` | not exercised by a test | not exercised | real build resolves all 46 either way |

- Settled decisions (do not re-report):
  - A committed list of published addresses, as Geoff allowed; it is the whole
    published set (196), not just the 46 dropped, so later list changes keep
    pages without more work. Adding new addresses at each publish is manual.
  - The kept page names neither list it was on: the list holds paths only.
  - Kept pages are not linked from the city page and stay in the sitemap.
  - The site build uses a copy of #448's `cities.yaml` at `site/cities-spread.yaml`
    (untracked, not in the change), because `load` resolves methods, images and
    the repository from the config's folder.
- Known limitations and out of scope: a published address with a `-2`
  collision suffix would not resolve (none exists); the build would stop and
  say so.

## Verdict, kept-corners-1, round 1

- Tree: c770580dfbc9db1bd40be94a1e4bd8342d937107
- Verified the tree and reverse-checked the diff. The committed list has 196 distinct addresses covering exactly the 22 configured cities. All 217 focused tests passed. I used synthetic rankings for the additional checks below. The published build and rebuilt rankings are outside this snapshot.
- KC-01 (confirmed, blocking), site/build.py:420–439, 5229 and site/corner_pages.py:321–324. The parser validates only the last slug and the build visits only configured cities. With `_kept_town` and the lines `Bad Town/corner/a-b` and `missing/corner/a-b`, load accepted both and the entire build succeeded without either page. A typo or a removed city silently drops its published addresses. Validate the city segment against SLUG and fail the build for published city IDs absent from the configuration. Test both cases.
- KC-02 (confirmed, blocking), site/corner_pages.py:284–311, 327–339 and tests/test_site.py:test_a_published_address_now_listed_under_another_shows_that_corners_page. In _kept_town, set row 6 to the same street names as row 1. Elm at (37, -122) gets `elm-street-main-street-96e149`. Publish that address and restore row 6 to Pine. Elm is still listed at the same point under `elm-street-main-street`, but kept raises ValueError for its old tagged address. The mock bypasses the lookup that fails. Resolve an old place tag against the matching name and coordinates even when the name is now unique. Exercise the real ranking in the test. Keep failing on genuinely ambiguous old addresses. This matters for the tagged Concord entry already in the list.
- Verdict: changes required

## Handoff, round 2

- Tree: `9c24522173f95c77af1f8cf546363eb537c6d795`
- Snapshot: `/tmp/bsc-review/kept-corners-r2/` (tree/ and staged.diff, the
  whole change against the base)
- KC-01, fixed: `build.published_corners` now checks the city part against
  `SLUG` too (`Bad Town/corner/a-b` is refused), and `build.load` refuses a
  list naming a city the config does not show (`_published_here`), so a
  mistyped or dropped city stops the load instead of losing its pages. Test:
  `test_published_corner_pages_of_a_city_the_site_does_not_show_stop_the_load`
  (both cases).
- KC-02, fixed: `corner_pages._slugs` now also indexes every corner by its
  streets with its place tag (`<base>-<_at(lat, lon)>`), after the current
  addresses (which win). A tagged address whose streets are now unique finds
  its corner; if that corner is listed, its listed page is shown at the old
  address. An untagged address whose streets are now shared still names no
  one corner and stops the build. The mock test is replaced by one on a real
  ranking, your scenario (row 6 named as row 1, then back to Pine), through
  `kept` and a full `site.build`, plus the ambiguous case.
- Checks: `make lint` pass; `make typecheck` pass; `pytest tests/test_site.py`
  175 passed. Re-probe on #448's config: the same 46 kept, load passes
  (all 22 cities shown).

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| KC-01 | medium | yes | build.py `published_corners`, `load` | fixed (round 2, accepted) | `test_published_corner_pages_of_a_city_the_site_does_not_show_stop_the_load` |
| KC-02 | medium | yes | corner_pages.py `_slugs` | fixed (round 2, accepted) | `test_a_published_address_now_listed_under_another_shows_that_corners_page` |

## Verdict, kept-corners-1, round 2

- Tree: 9c24522173f95c77af1f8cf546363eb537c6d795
- KC-01 resolved. Both the malformed city and the unconfigured city now stop loading. The 196 distinct committed addresses cover exactly the 22 configured cities.
- KC-02 resolved. The old tagged Elm address returned the listed page while Elm ranked first and a kept page at the same coordinates after it fell to sixth. I also confirmed that an in-city corner wins over a same-named corner outside the city. The regression test now uses an actual synthetic ranking and checks ambiguous untagged addresses.
- Verified the tree and reverse-checked the diff. All 218 focused tests passed. The published build and rebuilt city rankings were outside the snapshot. No open findings.
- Verdict: accepted
