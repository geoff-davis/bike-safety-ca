# Review: review3-tail

The last four findings of site review 3 (2026-12-11), in one change.

## Current state

- Status: ready for reviewer (loop 2, round 1: merge of main)
- Next action: reviewer reviews loop 2, round 1
- Base commit: `e6bce0802374eefe0fece21f97890dd055f7b2c9`; snapshot: `/tmp/bsc-review/review3-tail-2-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `review3-tail-2`, round 1 of at most 3 (loop 1 accepted in round 3)
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), no pane of its own (polls this file), worktree `/home/geoff/Projects/personal/bike-safety-ca-review3-tail`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-11T23:10:38Z

Please end your round with the template line `- Verdict: accepted` or
`- Verdict: changes required` under "Review, round 1": the merge script reads
only that line.

## Handoff, round 1

- Tree: `b9d0684fa3127d53c5745719c0a35a9cd8387afe` (the staged files, this file aside)
- Tier: Standard
- Intended behavior and acceptance criteria:
  1. Hospital headline (review "Minor", last bullet but one). The opening key
     points of a hospital profile (the "totals" bullets, which the state page
     shows as its headline figures) give one figure per age group: the middle
     of the low and high bounds that the suppressed counts allow, rounded as
     usual, with "about" when the bounds differ. For example, "120.6 to 120.8"
     becomes "about 120.7", and "2 to 3% against 29%" becomes "about 2% against
     about 29%". The user approved midpoints in the thread. The tables and every
     other key point keep their ranges. Which group is named highest or lowest
     is unchanged (`_pick` still uses the ranges). New code: `_point`,
     `_rate_point`, `_share_point`, and a `text` parameter on `_ends`.
  2. Corner names repeating a street (review "Minor"), for example "East
     Homestead Road / Homestead Road / Lawrence Expressway". The new
     `junctions.one_name_each` keeps one name per street. Two names are the
     same street when their `street_key`s are the same after `_joined`. It
     keeps a name of the street's own type first, then the one with the fewest
     words (which drops the compass word). Other names keep their order. It is
     used in `describe` (before the cap of three names) and in
     `model/ranking.py` on `sites.name`, because tables processed earlier still
     hold the doubled names. Los Altos's print `corner-2` matches the map's name
     exactly, so its `at:` changes to the new name.
  3. County expressway or state highway note (review M6). Under a corner in the
     city page's risky and stand-out tables and in the region page's columns,
     next to the city line note, there is now a line saying "On a state
     highway", "On a county expressway", or both. `road_owner` reads the
     ranking's `street_keys`:
     - A state route is a key `RT <n>`. El Camino Real is keyed `RT 82`.
     - Bayfront Expressway is SR 84 under its own name.
     - The county expressways are Santa Clara County's eight: Almaden, Capitol,
       Central, Foothill, Lawrence, Montague, Oregon and San Tomas.

     `road_note` finds the corner by its number in the list and checks its name,
     as `line_note` does.
  4. Stand-out list PDF (review "Minor"). `report map --ranking` now also
     writes `unusual_list.md` (and `unusual_list.pdf` with `--pdf`) when any
     corner stands out. It holds the top `--top` stand-out corners, with the
     same columns as the city page's table. The site publishes it as
     `<city>-unusual-corners-list.pdf`, labelled "Stand-out corners list".
     `unusual_list` is reserved as a print name. The guide describes the file.
- Changed areas and affected producers and consumers: `hospital/profile.py`
  (key points only), `network/junctions.py`, `model/ranking.py` (streets
  column), `site/build.py` (notes, PDF names), `report/ranking.py` and
  `report/__main__.py` (new list), `config.py` (`MADE_BY_PDF`),
  `config/los_altos.yaml`, `docs/guide.md`.
- Pattern inventory: `line_note` has three call sites (city page stand-out
  table, city page risky table, region columns), and each now adds
  `road_note`. `" / ".join` builds corner names only in `junctions.describe`.
  `movement.py` and `events.py` join other things.
- Verification: `make check` | staged tree above | 1761 passed, coverage 93.43%
  | slow tests deselected | bsc-implementer-5
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | range gives "about" + midpoint; exact figure stays | `test_the_opening_points_give_one_figure_for_each_range` | caught | |
  | `(suppressed)` kept on the point | same test | caught | |
  | key-point lines use points | `test_one_clear_end_is_named_when_the_other_is_not` | caught | expectations changed from "1 to 2%" to "about 2%" (midpoint of 1 and 2%) |
  | doubled street dropped; typed name kept; two typed streets kept | `test_a_corner_names_each_street_once` | caught | |
  | owner kinds, both, none, look-alikes | `test_a_corner_on_a_state_highway_or_county_expressway_says_so` | caught | |
  | note only for the matching corner number and name | same test | caught | |
  | list written and printed with the stand-out view | `tests/test_commands.py` (unusual view block) | caught | |
  | list published and labelled | `tests/test_site.py` `_outputs` | caught | |

- Settled decisions (do not re-report): midpoints in the opening key points
  (user's call). The tables keep their ranges. The owner note is generic ("a
  state highway"). It does not name which road, because `streets` and
  `street_keys` are not in matching order. Only Santa Clara County's
  expressways are listed as county roads.
- Known limitations and out of scope: corner names change on the site only
  after each city's model is rerun (the ranking CSV is written by `model`).
  The Los Altos print `corner-2` then needs that rerun before `report --pdf`.
  The site's printed city page is how the notes reach PDFs. The crash map's
  pop-ups do not show the owner note.

## Review, round 1

Changes required for review3-tail-1, round 1.

- **R3T-01 (confirmed, blocking)** — `src/bike_safety_ca/report/__main__.py:299–306` and `src/bike_safety_ca/site/build.py:1616–1627`. The new stand-out list persists when a rerun has no stand-out corners. I ran the report command with a synthetic ranking that had one stand-out corner, then reran in the same output folder with zero. The previous `unusual_list.md` and `unusual_list.pdf` remained, and the latter was still selected by the site's PDF publishing function. Refresh or retire the generated list when the ranking no longer has corners to list.
- **R3T-02 (confirmed, blocking)** — `src/bike_safety_ca/report/ranking.py:572–592`. The standalone list always prints five columns. With a synthetic crash map carrying a repeated pattern, the generated city table adds “Pattern on the crash map” and shows “2 of 3: right turns.” The stand-out list generated from that ranking drops both the column and its value, contrary to the stated table parity. Include the pattern column when the corresponding city table has it.

All 526 targeted hospital-profile, junctions, site, command, ranking, and movement-page tests passed. The synthetic name and ownership checks gave the expected labels. Chrome printed the default 20-row synthetic stand-out list on one page with the crash credits. The staged diff reverse-check passed.

- Verdict: changes required

## Handoff, round 2

- Tree: `7ab5afad01889dd300686a99374c517ec3e8f7df` (the staged files, this file aside)
- R3T-01, fixed: `ranking.write_unusual` takes `None` or an empty table. With
  nothing to list it removes `unusual_list.md` and `unusual_list.pdf` from the
  output folder and writes nothing. `report map --ranking` now always calls it.
  Test: the end of the unusual-view block in `tests/test_commands.py` reruns
  with no stand-out corner, over a planted PDF, and asserts both files are gone.
  `test_the_stand_out_list_gives_the_crash_maps_pattern_where_it_has_one` covers
  the same directly.
- R3T-02, fixed: the list has the city page's "Pattern on the crash map" column
  when the crash map just written holds a pattern for any listed corner. It
  shows "<n> of <m>: <pattern>", or "None repeated" for the others, keyed by
  number and name as `site.map_shared` keys them. The column is left out when
  no corner has a pattern, as on the city page. To share the parsing, the map
  reading moved from `site/build.py` into `report/ranking.py`
  (`MAP_CORNERS`, `held_unusual`, `shared_patterns`). `site._map_unusual` and
  `site.map_shared` now call them. One change in behaviour: `shared_patterns`
  also refuses a boolean corner number, as `map_holds` already did.
- Verification: `make lint`, `make typecheck`, and
  `pytest tests/test_ranking.py tests/test_commands.py tests/test_site.py -m "not slow"`
  (172 passed) on the staged tree above, run by bsc-implementer-5. The full
  `make check` runs again before the commit.

## Review, round 2

Changes required for review3-tail-1, round 2.

- **R3T-01 (confirmed, still blocking)** — `src/bike_safety_ca/report/ranking.py:681–693`. A zero-corner rerun now removes the list. A changed, nonempty ranking can still leave an outdated PDF advertised by the site. I ran the report command with `--pdf` on a synthetic ranking, changed which corner stood out, then reran without `--pdf` in the same folder. The Markdown named the new corner, while the site's download selector still chose the PDF from the first run. Retire the PDF or suppress that download when its contents have been superseded.
- **R3T-02 (confirmed, still blocking)** — `src/bike_safety_ca/report/ranking.py:634–651` and `src/bike_safety_ca/report/__main__.py:300–309`. The list now prints patterns it can match. It also prints “None repeated” for a corner the map does not hold. With a synthetic ranking of two corners and a map containing only the first, the city table gives the second corner “Not available,” while the list says “None repeated.” Pass which rows the map actually holds as well as their patterns, so the list can make the same distinction.
- **R3T-03 (confirmed, documentation mismatch)** — `docs/guide.md:662–663`. Chrome printed a synthetic default 20-row list with ordinary wrapped street names and repeated-crash descriptions across two Letter pages. The guide calls it a one-page list. The same list with the pattern column omitted fit on one page. The description should allow the list to run onto another page when its rows need the space.

All 527 targeted tests passed. Synthetic runs reproduced the two remaining cases and confirmed that the original zero-corner and missing-pattern-column cases now pass.

- Verdict: changes required

## Handoff, round 3

- Tree: `3bd2aa570bd38cc9b5bd844936b990cb52b6f8fd` (the staged files, this file aside)
- R3T-01, fixed: a run that writes the list without `--pdf` also removes an
  `unusual_list.pdf` an earlier run left, so the site never publishes a PDF
  older than the list. With no corner to list, both files go, as in round 2.
  Test: `test_the_stand_out_list_gives_the_crash_maps_pattern_where_it_has_one`
  plants a PDF, rewrites without `--pdf`, and asserts that it is gone.
- R3T-02, fixed: `report map` passes the corners the map holds, by number and
  name, as `held` along with the patterns. A listed corner the map does not
  hold reads "Not available", as on the city page. "None repeated" is kept for
  a held corner whose crashes share nothing. Same test, with a map holding
  only the first of two corners.
- R3T-03, fixed: the guide no longer calls the list one page. It says the list
  can run onto a second page when the crash patterns are long. The
  docstring says "printed list".
- Verification: `make lint`, `make typecheck`, and
  `pytest tests/test_ranking.py tests/test_commands.py tests/test_site.py -m "not slow"`
  (172 passed) on the staged tree above, run by bsc-implementer-5. The full
  `make check` runs before the commit.

## Review, round 3

Accepted for review3-tail-1, round 3.

- **R3T-01 resolved.** In a synthetic command test, a non-PDF rerun with a changed ranking updated the Markdown and removed the previous PDF from the site's download selection. A PDF rerun published the new list, and a zero-corner rerun removed both artifacts.
- **R3T-02 resolved.** With a synthetic map and ranking, the standalone list and city table agree on the known pattern, absence from the map, and a held corner without a repeated pattern.
- **R3T-03 resolved.** The guide now accounts for the added pattern column taking the printed list onto a second page.

All 527 targeted hospital-profile, junctions, site, command, ranking, and movement-page tests passed. The staged diff reverse-check passed.

- Verdict: accepted

## Loop 2: merge of main

- Loop ID and round: `review3-tail-2`, round 1 of at most 3
- Implementer: `bsc-implementer-5` (Claude), no pane (polls this file)
- Reviewer: `bsc-reviewer-2` (Codex)
- Expires (UTC): 2026-12-11T23:10:38Z

## Handoff, loop 2, round 1

- Tree: `45bb01d3d0d056a83a15843288ffce4a11ddae7e` (the staged merge, this file aside)
- Why: the merge script stopped on PR 285 because it conflicted with `main`
  (`8ac76a62`). `main` is merged into the branch. The only conflict was at the
  end of `tests/test_site.py`, where both sides appended a test (this branch's
  `test_a_corner_on_a_state_highway_or_county_expressway_says_so`, and main's
  `test_the_residents_report_lists_the_places_the_plan_lines_name`). Both are
  kept, unchanged. `docs/guide.md` and `src/bike_safety_ca/site/build.py`
  merged without conflict.
- Snapshot: `staged.diff` is `git diff --cached origin/main`, so it shows this
  branch's change on top of the new main. It has the same 15 files and the
  same counts (587+, 52-) as the tree accepted in loop 1. The tree is the
  merged staged files.
- Verification: `make check` on the merged tree passed, with 1785 tests (main
  added tests), run by bsc-implementer-5.
- Please end with the template line `- Verdict: accepted` or
  `- Verdict: changes required` under "Review, loop 2, round 1".

## Review, loop 2, round 1

- Reviewer: bsc-reviewer-2

Both tests at the conflict site are present as separate functions. The site changes compose the road-owner note with the current city-line note, and the stand-out list still uses the shared map-pattern reader and download registration. The staged diff reverse-checks against the merged snapshot. I relied on the implementer's reported `make check` run for the merged tree.

- Verdict: accepted
