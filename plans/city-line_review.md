# Review: city-line

## Current state

- Status: complete (round 2 accepted)
- Next action: commit when the user asks
- Base commit: `260d36a`; snapshot: `/tmp/bsc-review/city-line-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `city-line-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-city-line`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-01T18:06:13Z`

## Handoff, round 1

- Tier: Standard
- Problem: the ranking's `in_city` is a point-in-polygon test against the
  Census's simplified (1:500,000) city limit. On a boundary street the
  corners fall either side by chance: El Camino Real between Los Altos and
  Mountain View is the real line, but every corner on it lies 8 to 32 m
  inside the Los Altos outline. Decision (Geoff, 2026-12-01): a corner within
  30 m of the limit is on the city line, counts for the city whichever side
  it falls, and says which city is across the line.
- Intended behavior and acceptance criteria:
  - `model/ranking.py`: `LINE_M = 30`. The ranking gains `on_city_line`
    (within `LINE_M` of the limit's boundary, inside or out; NA without a
    limit) and `shared_with` (other incorporated places within `LINE_M`,
    "A; B", from the Census place outlines; empty when none or when the
    outlines are not given). `in_city` keeps its meaning.
  - `neighbours(sites, places, city)`: incorporated places only (a
    census-designated place such as Stanford is not a city), the city itself
    left out by name.
  - `model/__main__.py`: `--boundaries` (default `data/raw/boundaries`, as
    the sensitivity check); the place outlines are used if present, else a
    note is printed and `shared_with` stays empty.
  - `report/ranking.py`: `_in_city` (used by `top`, `circles`) keeps rows in
    the city or on its line. `why()` ends with " On the city line with X." or,
    with no named city, " On the city limit." A ranking written before these
    columns behaves as before.
  - Not claimed: that the neighbour lists the corner. Its own ranking has it
    only if its area reaches across the line (Mountain View's does not today).
- Changed areas and consumers: `ranking.COLUMNS` (CSV and GeoJSON gain two
  columns); `ranking.top`/`circles`/`markers`/`markdown` (crash map list,
  risk circles, top-corners PDF) and the site's corner list via
  `ranking.markers`. `docs/guide.md` column table and paragraph.
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` | staged tree | 750 passed | slow deselected | implementer |
  | reran model and report for four real cities | staged tree (before the wording change) | rankings' top-50 order unchanged; 81/34/57/26 corners on the line; labels: Los Altos El Camino corners with Mountain View, one with Palo Alto; Palo Alto Sand Hill with Menlo Park; Embarcadero/El Camino on the limit (Stanford is unincorporated) | — | implementer |

- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | line corner outside the city is listed | `test_a_corner_on_the_city_line_is_listed_and_says_so` | caught | |
  | label with a neighbour, without one, none off the line | same | caught | |
  | neighbour found either side of the line; CDP and far points left out; own city excluded | `test_a_corner_on_the_line_is_shared_with_the_city_across_it` | caught | made-up squares |
  | command writes the columns; some but not all corners on the line | `test_the_command_writes_the_ranking_as_a_table_and_a_map_file` | caught | demo city |
  | old ranking without the columns | existing report tests | caught | |

- Settled decisions (do not re-report): 30 m; `in_city` unchanged; the
  neighbour's own area is a data matter, not this change.
- Known limitations: places named differently in the Census and the config
  (e.g. bracketed names) are compared by `NAME` only for excluding the city
  itself.

## Review — city-line-1, round 1

Verdict: **accepted, round 1**. No blocking correctness findings identified.

Reviewed ranking construction/schema/writing, command boundary-file lookup, incorporated-place filtering, report selections/notes and the changed tests. `in_city` retains its original strict point-in-polygon meaning. `on_city_line` uses the configured projected metre CRS and an inclusive distance comparison against the limit boundary; both flags remain nullable without a limit. Neighbour names are computed only for line corners, exclude the configured city, use the existing incorporated-place helper, and sort/deduplicate before joining. Missing place outlines leave names empty with a CLI note. Model scores and ranking order are not changed by the added metadata. CSV/GeoJSON columns and downstream city/top/circle/site-list consumers are aligned with the new flags and wording.

Executed the actual AST-extracted report filter with dataframe/series stand-ins for six cases: old rankings, outside line-corner inclusion, no limit, no flag columns, CSV boolean strings and all-outside selection. All returned the expected ordered ranks. Executed the actual `_line` for six named/unnamed/off-line/nullable cases and the actual neighbour aggregation lambda for sorting/deduplication; all passed. All five changed Python files compile. Read the real-helper synthetic neighbour and command tests, but did not run the geometric distance/spatial-join/model pipeline.

These focused checks use stand-ins for dataframe operations; this environment lacks the project numerical/geospatial test dependencies. The reported 750 passing tests and real-city reruns/labels were not independently reproduced. No protected paths, records or real maps were opened. The 30 m rule, unchanged `in_city`, and neighbour-area coverage limitation are treated as settled decisions.

Ledger: no findings; city-line-1 accepted at round 1. Implementer releases the reviewer lock. Acceptance does not authorize commit, push, merge, publication or deployment.

## Handoff, round 2

- One added change: `site/cities.yaml` points Los Altos's downtown study at
  `los_altos_downtown_2026-12-01/downtown/site` instead of `_2026-11-30q`,
  at walkbike-routes' request (made from their main in a clean checkout).
  The implementer compared both folders: `site.json` and `map.html` are
  byte-identical. Real site rebuilt, checks pass.

## Review — city-line-1, round 2

Verdict: **accepted, round 2**. No findings.

The added YAML change updates only Los Altos's downtown routes export date to `los_altos_downtown_2026-12-01/downtown/site`, as requested in the handoff. Parsed the snapshot YAML and verified the exact route entries: the schools path remains unchanged, and the downtown path retains the existing export-folder layout and relative-to-`--root` convention used by the site loader. Verified Git blob hashes for all five changed Python files against the round-1 snapshot identities; they are unchanged from the accepted review, so no additional code tests were needed for this path-only addition.

The export destination is outside the snapshot and was not accessed. Its existence, byte equality with the previous export and the successful real-site rebuild are implementer-reported evidence, not independently reproduced checks. No protected paths, records or real maps were opened. Round-1 validation limits continue to apply.

Ledger: no findings; city-line-1 accepted at round 2. Implementer releases the reviewer lock. Acceptance does not authorize commit, push, merge, publication or deployment.
