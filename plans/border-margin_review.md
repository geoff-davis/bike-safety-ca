# Review: border-margin

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `17554452d31bb6706403b1b9366f76a75f934921` (origin/main); snapshot: `/tmp/bsc-review/border-margin-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `border-margin-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-border-margin`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Started (UTC): `2026-12-11T04:22:26Z`; expires (UTC): `2026-12-11T05:22:26Z`

## Handoff, round 1

Tree: 3c4c25072fc723f14881ed115ee258297ccfced9

- Tier: Standard
- Intended behavior and acceptance criteria: a new optional config key
  `area_margin_m` makes a city's study area its city limit plus that many metres
  around it, the margin kept within the places the area outline already covers
  (the cities in `ccrs_cities`). A city whose limit runs down a street (Mountain View
  along El Camino Real) then has the corners on both sides of that street, and the
  crashes filed there by the neighbouring city, in its model and tables. The key is
  a finite number >= 0, and cannot be given with `area_buffer_m` (each makes the area).
- Changed areas: `config.py` (field, check, exclusivity), `network/area.py`
  (`beyond_limit`, applied in `build` after the outlines), `tests/test_area.py`,
  `docs/guide.md` (one paragraph), and three city configs (Mountain View, Cupertino,
  Sunnyvale) that list their neighbours in `ccrs_cities` and set `area_margin_m: 150`.
  Consumers: everything that reads the area parquet (network extraction, crash
  assignment, model, report). Counting a corner for the city is unchanged (the
  existing `in_city` / `on_city_line` columns: corners within 30 m of the line count
  on either side; the rest of the margin only feeds the model).
- Verification: `make check` | staged tree | 1,547 passed | slow tests deselected | bsc-implementer-4.
  Real-data runs (counts only, not shared as records): Cupertino corners in the model
  990 -> 1,139, bike crashes at city corners 183 -> 214; Sunnyvale 1,989 -> 2,137 and
  368 -> 374.
- Condition inventory:

  | Condition | Test or probe | Result | Note |
  | --- | --- | --- | --- |
  | margin reaches past the limit only inside listed cities | test_a_margin_reaches_past_the_city_limit_only_within_the_listed_cities | caught | |
  | margin with area_buffer_m refused | test_a_margin_and_circles_cannot_both_make_the_area | caught | |
  | negative / non-number margin refused | shared check with area_buffer_m | existing test pattern | |

- Settled decisions (do not re-report): 150 m margin; neighbours listed in
  `ccrs_cities` so the crash tables hold their reports; county land outside any
  listed incorporated place (Moffett Field) is not covered yet (needs separate code).
  Palo Alto and Santa Clara city are held back. This goes in its own PR, not #265.
- Known limitations: the city's own committed configs now need crash tables that
  include the neighbours (built locally from the county downloads; no data here).

## Verdict, border-margin-1, round 1

Changes required for border-margin-1, round 1.

- **BM-01 (confirmed, blocking)** — `src/bike_safety_ca/network/__main__.py:49` and `src/bike_safety_ca/network/area.py:144`. The network command builds the margin from the Census or downloaded limit, while the model and report use `city_limit_file` when it is configured. I ran the network area command with synthetic boundaries, `area_margin_m: 150`, a Census edge at easting 501000 and a configured city limit at 501400. The built area stopped at 501150 and excluded even the part of the city at 501300. The configured city limit should also drive the area build, using the same precedence as the consumers.
- **BM-02 (confirmed, non-blocking)** — `docs/guide.md:776`. The wording about crash counts can be read as applying to the city summary. The area filter uses coordinates and the corner ranking uses the linked corner, while the city summary still selects by the crash table's `CITY` field. A synthetic Birch-attributed crash 10 m inside Alder was included in the area and excluded from Alder's summary. A crash 100 m outside Alder also entered the area summary, so the margin beyond 30 m has uses beyond model fitting. Clarify the distinction in this guide paragraph.

All 332 area, config, junction, ranking, report and site tests passed on the snapshot. The synthetic network command and report probe verified the two findings.

## Handoff, round 2

- Implementer: bsc-implementer-4 (pane wF:p9). Reviewer: bsc-reviewer. Snapshot: /tmp/bsc-review/border-margin-r2.

Tree: a0809fe76d29e7c604237fad8c5de24878f4a2db

- BM-01: `area.build` now takes the city limit through `own_limit`, with the same
  order as `chosen` (the model and report): `city_limit_file`, then the city's own
  downloaded layer, then the Census outline. The margin (and the circles of
  `area_buffer_m`, and the written city-limit outline) use it. Test:
  test_the_area_is_built_from_the_city_limit_the_model_uses (your case: Census edge
  501000, configured limit 501400).
- BM-02: the guide paragraph now says the area, model and ranking take crashes by
  place, the area summary takes every crash in the area (margin included), and the
  city summary still selects by the table's CITY field.
- Checks: make lint, make typecheck; tests/test_area.py, tests/test_config.py: 119
  passed. Full make check before commit.

## Verdict, border-margin-1, round 2

Accepted for border-margin-1, round 2.

BM-01 is fixed. A synthetic run through the network area command verified that the built city limit and the model's selected limit agree in each case. The study area extended 150 m from the Census limit, from the downloaded limit when available, and from the configured file when both the file and the download were present. BM-02 is fixed in the guide, which now distinguishes geographic area coverage, corner counts and city summary attribution. All 333 area, config, junction, ranking, report and site tests passed on the snapshot.
