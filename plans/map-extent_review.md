# Review: map-extent

## Current state

- Status: complete (round 1 accepted)
- Next action: commit when the user asks
- Base commit: `e607a11`; snapshot: `/tmp/bsc-review/map-extent-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-extent-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-map-extent`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-01T00:12:21Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria:
  - New optional config key `map_margin_m` (metres, 0 or more, finite;
    checked like `area_buffer_m`).
  - When set, `report map` builds a view = city limit buffered by the
    margin, and the crash map shows only crashes whose point is within the
    view and draws only the street parts inside it (`movement.clipped`:
    clip, explode to single lines). The area menu's second choice reads
    "within <m> m of <city>" instead of "whole area".
  - Intersections (`place`), street names and bearings still come from all
    streets, so a crash near the edge keeps its corner and diagram.
  - Unset: the map is exactly as before ("whole area", all streets in the
    crash bounding box + 400 m).
  - Set without a city limit: `report map` stops with a parser error.
  - `config/los_altos.yaml` (pooled with five neighbours since #34) sets
    `map_margin_m: 300`.
- Changed areas and affected producers and consumers:
  - `src/bike_safety_ca/config.py`: field and check.
  - `src/bike_safety_ca/report/movement.py`: `build(view=, view_label=)`,
    `clipped()`, `page(view_label=)` fills `/*AREA*/`.
  - `src/bike_safety_ca/report/movement_map.html`: `/*AREA*/` marker in the
    area menu (filled in the same one-pass substitution as the others).
  - `src/bike_safety_ca/report/__main__.py`: builds the view from the city
    limit.
  - Consumers: printed framings (`prints:`, `predicted_risk.pdf`) print the
    same page; risk circles and ranked corners are already limited to the
    city (`ranking._in_city`), so they sit inside the view.
- Pattern inventory: `whole area` appears once in the template; now the
  marker. The `filters()` caption reads the selected option's text, so it
  follows the label.
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` | staged tree | 733 passed, coverage 93.37% | slow tests deselected | implementer |
  | `report map` on a real city with and without the key | staged tree | 8.4 MB → 0.73 MB; in-city crash count 167 → 166 (one crash whose report names the city is 2.7 km outside the limit; documented) | — | implementer |

- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | crash outside view dropped | `test_a_view_keeps_the_map_to_the_streets_and_crashes_inside_it` | caught | 2 rows → 1 |
  | street points inside view | same test | caught | bounds check with 1e-4° slack for 5-decimal rounding |
  | street crossing the view still drawn | same test | caught | street classes compared |
  | label filled / default | same test | caught | |
  | bad `map_margin_m` values | `tests/test_config.py` parametrized cases | caught | |
  | no city limit with the key | real-run probe only | not exercised by a test | `parser.error` |

- Settled decisions (do not re-report):
  - Crashes are kept by their recorded point, not by the report's city
    name; a far-off crash whose report names the city is left off the map
    (summaries still count it).
  - The model, rankings and summaries are unchanged; only the drawn map is
    limited.
- Known limitations and out of scope: compact street encoding (a separate
  change); the shared-asset split for the site.

## Review — map-extent-1, round 1

Verdict: **accepted, round 1**. No blocking correctness findings identified.

Reviewed config validation/loading, the report CLI, drawing and placement paths, template substitution, tests, and PDF consumers. The margin is optional, finite and nonnegative, with booleans rejected; a zero margin activates clipping. The CLI buffers the city limit after conversion to the configured metre CRS and rejects a missing city limit. Filtering uses recorded crash points as settled in the handoff. Intersection placement, bearings and street names still receive the original full street table; only the drawing table is clipped and exploded. The unset path retains its former crash set, basemap selection and default label. Existing ranked-corner and PDF consumers receive the same generated page. No change to fitting, ranking or summary calculation was found.

Executed the actual AST-extracted validation loop and `_number`: None, zero, 300 and a fractional distance were accepted; negative, boolean, string, NaN and either infinity were rejected. Executed the actual `page` function against the snapshot template with standard-library stand-ins for unrelated configuration/code tables: default label, custom label, HTML escaping and one-pass substitution passed. All five changed Python files compile.

Read the synthetic clipping test and its checks for retained crashes, clipped street coordinates, crossing street classes and labels. Full clipping/placement execution, browser interaction, PDF rendering and the reported 733-test suite were not independently run: this environment lacks GeoPandas, Shapely, pandas and pytest. The implementer's real-city size/count probe was not reproduced. No protected paths, records or real maps were opened.

Ledger: no findings; map-extent-1 accepted at round 1. Implementer releases the reviewer lock. Review acceptance does not authorize commit, push, merge or publication.
