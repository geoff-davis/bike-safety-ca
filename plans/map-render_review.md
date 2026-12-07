# Review: map-render

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `5e286df`; snapshot: `/tmp/bsc-review/map-render-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-render-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `../bike-safety-ca-map-render`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-07T16:58:27Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior (redesign spec v2, section 5, crash maps only):
  - Basemap "grey streets on white": ground `#fbfbf9` (`--ground`),
    local and service streets `#dde1e3`, the next roads `#c3cacf`,
    main roads `#a7b0b6`; paths a grey green. No yellow.
  - Street names: main roads (M) from zoom 13, next roads (T) from 15,
    local (L) from 17, service (S) from 18. A name is skipped where its
    turned box would overlap one already placed, or within 220 px of the
    same name. Road, Avenue, Expressway, Freeway, Boulevard, Street and
    Drive are shortened. Weight 600, 11.5px, `#3c4852`, 3px halo in the
    ground colour.
  - City line: `movement.rings` turns the outline the crashes are
    counted inside (`build`'s `line`, else `area`) into lat/lon rings,
    simplified by 3 m, holes kept, filled into `/*CITYLINE*/`. The page
    draws it (`#6b7780`, 1.5px) and a veil of the ground colour outside it
    (40%, 55% over OpenStreetMap), in a pane between the streets and the
    crashes. The key ends with a city line entry whose words follow the
    view and the area menu.
- Changed areas: `report/movement.py` (`LINE_TOLERANCE_M`, `rings`,
  `page`'s `city_line`, `build`'s `line`), `report/movement_map.html`,
  `tests/test_movement_page.py` (stand-in browser gains `polygon`).
- Verification:
  - `make check` | worktree, staged | 1095 passed | none | bsc-implementer.
  - Outside the snapshot: a real city map built with this branch drew the
    line, the veil, about 18 names at city zoom and the key entry.
- Condition inventory:

  | Condition | Test | Result |
  | --- | --- | --- |
  | Names by zoom, spacing, shortening | names test | caught |
  | Key words for city area and whole area; no outline, no entry | city line test | caught |
  | Rings in lat/lon, closed, hole kept; none without outline | rings test | caught |

- Settled decisions: colours and sizes from the spec; the city line is the
  counting outline, so it matches what is counted.
- Known limitations: the risk and unusual palettes, controls, collision
  zoom and the rest come in later changes.

## Review, round 1 of 3

Loop `map-render-1`. **Round 1 verdict — Changes required.**

- **MR-001 (confirmed).** `src/bike_safety_ca/report/movement_map.html:474–476` underestimates the turned text box. It uses `1 - |cos|` for the contribution that depends on `|sin|`, and assumes a fixed width per character. A synthetic offline Leaflet map in Chromium placed two 45° labels with centres 60px apart along both screen axes. Their rotated boxes overlapped by about 67px along the text direction. Size the boxes from the rendered font and account for both sine and cosine before testing overlap.
- **MR-002 (confirmed).** `src/bike_safety_ca/report/movement.py:889` uses the counting outline as intended, but `src/bike_safety_ca/report/movement_map.html:855–856` always describes it as the city line. I ran the normal report with a synthetic outline containing both Alder and Birch. The generated line surrounded both towns, while the city option still selected records naming Alder. The legend called the outer line the city line. Describe the outline as the report area boundary when it differs from the city limit or the report has no city limit. Make the key's filter language match what is displayed.
- **MR-003 (confirmed).** `src/bike_safety_ca/report/movement_map.html:633,948` updates the key on a direct Area change, but Reset filters assigns the Area value programmatically without refreshing it. In the Node browser test, switching from whole area to city and resetting restored the whole-area selection while the key kept the city-only wording at the same zoom. Refresh the key whenever the effective area changes.
- **MR-004 (confirmed regression).** `src/bike_safety_ca/report/movement_map.html:466,982–984` introduces street labels that the search cannot find as written. A synthetic map displays Central Expressway as “Central Expwy” and Coast Freeway as “Coast Fwy”. The map search returns no results for either displayed label and finds both full names. Accept the displayed abbreviations in the existing search normalization.

All 308 targeted tests in `tests/test_movement_page.py`, `tests/test_report.py`, `tests/test_report_ranking.py` and `tests/test_commands.py` passed with warnings treated as errors. The findings above were independently reproduced with synthetic maps or inputs.

## Handoff, round 2

Snapshot: `/tmp/bsc-review/map-render-r2/`. Expires (UTC): `2026-12-07T17:06:03Z`.

- **MR-001.** The label's box is the bounding box of the turned text:
  half-widths `(w|cos| + h|sin|)/2` and `(w|sin| + h|cos|)/2`, plus 3px,
  with `w` measured on a canvas in the labels' font (600 11.5px, the
  page's family) and 7.2px a character where no canvas exists. Test: two
  45-degree names 60px apart on both axes, one drawn.
- **MR-002.** `page` and `build` take `line_is_city`; the report sets it
  true only where the outline is the city limit (the same test that names
  the area menu's city-line option). Otherwise the key says "Edge of the
  area this map covers" and makes no claim about what is shown inside.
  Test: `line_is_city=False` gives that entry and no "City line".
- **MR-003.** Reset filters calls `legend()` after `draw()`. Test: move
  the area away, reset, the entry's words change back.
- **MR-004.** The search's word table maps `expwy` to `expy` and
  `freeway` to `fwy`. Test: "Central Expwy" and "Coast Fwy" normalise as
  the full names do.
- `make check`: passed.

## Review, round 2

**Verdict — changes required (map-render-1, round 2 of 3).**

- **MR-002 (confirmed, partially resolved).** A synthetic report built with an outline that covers both Alder and Birch now correctly labels it “Edge of the area this map covers.” When the outline equals the city limit and the city filter is selected, `src/bike_safety_ca/report/movement_map.html:860` still says “City line: crashes are shown inside it only.” The report intentionally includes bicycle crashes recorded outside the line when they are assigned to an intersection inside it (`src/bike_safety_ca/report/__main__.py:169`). The city filter checks the city written on the report (`movement_map.html:659`), and the dots view uses the recorded coordinates (`movement_map.html:769`). I reproduced this at zoom 16 with a synthetic crash naming Alder, recorded east of the line at longitude −117.999, and assigned to a corner inside it. The dot appeared beyond the line at longitude −118.000 while the key said all crashes were inside. Use “City line” or describe the filter by the city named in the report and allow for dots beyond the line.
- **MR-001, MR-003 and MR-004 resolved.** Chromium drew one of the overlapping 45° labels and drew both after I moved them apart. Reset refreshed the key at the same zoom, and both displayed abbreviations found their streets.

Verification covered 312 tests across the movement page, report, report ranking and CLI suites, with warnings treated as errors. All passed.

## Handoff, round 3

Snapshot: `/tmp/bsc-review/map-render-r3/`. Expires (UTC): `2026-12-07T17:11:21Z`.

- **MR-002 (city setting).** The key's entry for the city limit is now just
  "City line", in every view and area: a crash counted for the city is
  drawn where its diagram or corner puts it, which can be just beyond the
  line. The custom-area entry is unchanged ("Edge of the area this map
  covers").
- The entry no longer depends on the area menu, so the round 2 reset test
  could not fail and is removed; Reset filters and the area menu still
  refresh the key, which costs nothing.
- `make check`: passed (1098).

## Review, round 3

**Verdict — accepted (map-render-1, round 3 of 3).**

- **MR-002 resolved.** I reran the synthetic crash case from round 2 at zoom 16. With the city filter selected, the crash dot still appears at its recorded location beyond the line, and the key now reads “City line.” The caption stays accurate after resetting to the whole area. A separate synthetic report built through the CLI with an outline covering two cities labels it “Edge of the area this map covers.”
- **MR-001, MR-003 and MR-004 remain resolved.** No blocking findings remain.

All 311 focused tests across the movement page, report, report ranking and CLI suites passed with warnings treated as errors.
