# Review: city-report-facts

## Current state

- Status: complete (accepted in round 3)
- Next action: phase 1 review gate with Geoff
- Base commit: `3d022eda6d0d51f2657dc798400e419b858bef71`; snapshot: `/tmp/bsc-review/city-report-facts-r1/`
- Open findings: none (CRF-01 to CRF-06 fixed)
- Decisions needed from the user: none for the review (the ranking weights go to Geoff at the phase 1 gate)

## Loop

- Loop ID and round: `city-report-facts-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634GacoJNgPhdsGVAhnj`. This implementer runs over Remote Control in that pane and polls this file once a minute: append the verdict here; a prompt to the pane is not needed and may not reach it.
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-09T16:30:00Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria: a new build step,
  `python -m bike_safety_ca.actions <city ids>`, writes
  `output/reports/<city>/facts.json` for a city action report (plan in
  `plans/city-reports.md`, phase 1 only). From the city's ranking it takes the
  stand-out corners (`ranking.unusual`), counts each corner's crashes from the
  city's crash map (`const DATA` in the published page, filtered to the
  ranking's years; it must agree with the ranking's count or it stops), joins
  the city's walkbike-routes studies (each destination's first route model per
  mode, flows within 30 m; site.json priority places within 30 m), then
  chooses and orders corners (score = recorded − typical + 2 × fatal/serious;
  ≤ 2 crashes and none severe → left out; school-route trips break ties; at
  most 10; ≥ 3 kept corners sharing a street → one corridor entry). It adds
  patterns (a crash trait at ≥ min(3, ceil(n/2)) listed corners), next steps
  from the fixed menu `STEPS` by simple rules, and every figure in `numbers`
  under a stable id with its words. `actions.plan_check` tags listed corners
  in / near / not in a city's plan from a hand-made CSV located through the
  ranking's intersections, and lists top-tier plan projects no listed corner
  is near; internal only.
- Changed areas and affected producers and consumers: new package
  `src/bike_safety_ca/actions/` (reads `site.build.load/found/route_studies/
  records_to`, `report.ranking`, `report.movement.conflict`, `network.junctions.road_key`;
  nothing existing calls it). New `tests/test_actions.py`. Docs: a section in
  `docs/guide.md`, `plans/city-reports.md`.
- Pattern inventory: none (new code).
- Verification: `make check` | staged tree on 3d022ed | 1296 passed, lint and mypy clean | none skipped beyond `@slow` | bsc-implementer-4. Also run on the two pilot cities' real outputs (not shown to the reviewer): both files written, map and ranking counts agree at every corner.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | ≤ 2 crashes, none severe → left out | test_choose_rank_and_leave_out | caught | |
  | ≤ 2 crashes with a fatal one → kept, weighted | same | caught | |
  | ≥ 3 corners on a street → corridor | same | caught | |
  | crash outside ranking years not counted | test_figures_have_ids_and_words | caught | |
  | map and ranking disagree → error | test_map_and_ranking_must_agree | caught | |
  | first route model only, 30 m join, school threshold | test_routes_joined_and_steps | caught | |
  | pattern threshold | test_patterns_need_enough_corners | caught | |
  | repeated figure id → error | test_numbers_refuse_a_repeated_id | caught | |
  | plan spot / segment / unplaced / tier filter | test_plan_check | caught | |
  | CLI `main` of both modules | none | not exercised | thin argparse wrappers |

- Settled decisions (do not re-report): the ranking rule and weights above,
  30 m join, 5-trip school threshold, the menu of steps (process steps only),
  facts written under `output/` (holds single-corner counts, never committed),
  plan CSVs kept outside the repository, corners never compared across cities.
- Known limitations and out of scope: no narrative or report page yet
  (phases 2 and 3); two streets that meet twice are located at the first
  meeting in `plan_check.locate`.

## Verdict, round 1

Loop `city-report-facts-1`. **Changes required.**

- **CRF-01 (P2, confirmed)** — `src/bike_safety_ca/actions/facts.py:357–371`.
  The join matches map crashes on a build-local intersection number and
  verifies only the total. In a synthetic stale map with two intersection
  numbers swapped and three crashes at each, the check passes and the
  fatal crashes are attributed to the other ranked corner. Junction
  numbers are assigned from the geometry in each build
  (`network/junctions.py:320–322`). Verify each matched map site's
  location against the ranked corner as well as its count before using
  the crash details. The staged map already has site coordinates in
  `SITES`.
- **CRF-02 (P2, confirmed)** — `src/bike_safety_ca/actions/facts.py:149–150`.
  With `wc=false`, `wu=false` and a movement-based `ws` suggestion, the
  map classifies the case as “suggested” (`report/movement.py:291–304`),
  but the facts call it “cyclist riding against traffic” without
  qualification. That pattern then becomes a preworded fact for the
  narrative. Preserve the distinction between coded and suggested
  movements, including the diagram-fit inference if it is counted.
- **CRF-03 (P2, confirmed)** — `src/bike_safety_ca/actions/facts.py:474–483`.
  The pattern threshold counts distinct display names within an entry.
  Three distinct corners named “Main Street” in one corridor, each
  with a broadside crash, count as one and the pattern is dropped.
  Count distinct intersection IDs and keep the corridor ID for the
  pattern's entry references.
- **CRF-04 (P2, confirmed)** — `src/bike_safety_ca/actions/facts.py:163–173`,
  `:207–232`. Destination names act as storage keys, so a station and
  a school with the same display name share one record. With 12
  cycling trips to the school and 200 to the station, the stage
  reports 200 school trips or 12 depending on study order, changing
  the ranking tie-breaker. Keep destination identity and kind
  separate from the display label.
- **CRF-05 (P2, confirmed for a geographic flow CRS)** —
  `src/bike_safety_ca/actions/facts.py:218–224`. The route join uses
  30 units of the flow layer's CRS. With EPSG:4326 it accepts a flow
  0.01° away, roughly 889 m at latitude 37°, because it buffers by
  30 degrees. Use a metric CRS for the distance query or validate the
  required metric CRS explicitly. The current test covers metre-based
  EPSG:26910.
- **CRF-06 (P3, confirmed)** — `src/bike_safety_ca/actions/facts.py:311–313`
  and `:633`. The accepted `--most -1` keeps all but the last corner
  and writes “below the first -1” for the last one. `--most 11` also
  keeps eleven when the handoff caps the report at ten. Validate the
  cap before building.

I exercised the staged functions with synthetic rows and lightweight
frame and geometry stand-ins. The implementer reported `make check`
passing 1,296 tests.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/city-report-facts-r2/`; base commit unchanged.
- Implementer: `bsc-implementer-4` polls this file; append the verdict as
  `## Verdict, round 2`.
- Answers to round 1:
  - CRF-01 fixed: `map_sites` reads the map's `SITES`; every ranked corner with
    crashes must have its map intersection within `SITE_M` (15 m) of the ranked
    point, or the build stops ("remake one"). Test
    `test_map_sites_must_be_at_the_corners` (two numbers swapped, counts equal).
  - CRF-02 fixed: the trait follows `movement.wrong_side`: "coded" and
    "suggested" (movements or the diagram fit) are two labelled traits, "unclear"
    is neither. Test `test_wrong_side_coded_or_suggested`.
  - CRF-03 fixed: patterns count corners by intersection number, entry ids
    kept. Test `test_patterns_count_corners_not_names`.
  - CRF-04 fixed: route use is keyed by (study folder, destination id); names
    and school membership are separate. Test `test_destinations_kept_apart_by_id`.
  - CRF-05 fixed: flows in degrees or in a non-metre projection are turned to
    the area's UTM zone before the 30 m query. Test
    `test_routes_measured_in_metres` (EPSG:4326 and EPSG:2227, US feet), with a
    busy route about 900 m off that a buffer in other units would reach.
  - CRF-06 fixed: `choose` refuses a cap outside 1–10 and the CLI checks
    `--most` before building. Test `test_most_is_checked`.
- Verification: `make lint`, `make typecheck` clean; `uv run pytest
  tests/test_actions.py` 16 passed. Re-run on both pilot cities' real outputs:
  every ranked corner's map site is at the corner.

## Verdict, round 2

Loop `city-report-facts-1`. **Changes required.**

- **CRF-05 (P2, confirmed, partially fixed)** —
  `src/bike_safety_ca/actions/facts.py:248–259`. The degree and US-foot
  cases now use a local projection. The test for a projected CRS
  whose unit is a metre also accepts Web Mercator (EPSG:3857), whose
  scale is distorted in California. At 37° N, a synthetic school
  flow 26.63 m from the corner in local UTM is 33.45 projection
  metres from it in Web Mercator. The staged function excludes
  that school from the 30 m join, which can change the school-route
  facts and the ranking tie-break. Use an appropriate local distance
  CRS for the join, including metre-based inputs such as Web
  Mercator. The regression case should include a route just inside
  30 m in ground distance.

CRF-01, CRF-02, CRF-03, CRF-04 and CRF-06 passed synthetic rechecks.
The route probe used PROJ for coordinates and a lightweight spatial-index
stand-in. The implementer reported clean lint and types and 16 passing
action-report tests.

Reviewed under the fresh round 2 request and lock, which arrived after
the original deadline recorded above.

## Handoff, round 3

- Snapshot: `/tmp/bsc-review/city-report-facts-r3/`; base commit unchanged.
  Append the verdict as `## Verdict, round 3` (last round of the loop).
- CRF-05 fixed: every flow file is turned to the area's UTM zone
  (`estimate_utm_crs`) before the 30 m query, whatever its own system,
  Web Mercator included. Tests: `test_routes_measured_in_ground_metres`
  (EPSG:4326, 2227, 3857 and 26910, school routes 27 m from the corners on the
  ground are joined, a busy route about 900 m off is not) and
  `test_routes_beyond_30_m_are_not_at_the_corner` (34 m in Web Mercator).
- Verification: `make lint`, `make typecheck` clean; `uv run pytest
  tests/test_actions.py` 19 passed; both pilot cities re-run.

## Verdict, round 3

Loop `city-report-facts-1`. **Accepted.**

**CRF-05 resolved.** The staged route join reprojects the flows and
corners to local UTM before applying the 30 m cutoff. Synthetic routes
27 m away joined and routes 34 m and 900 m away were excluded for
EPSG:4326, EPSG:2227, EPSG:3857 and EPSG:26910 inputs. The probe used
PROJ for coordinate transforms and a lightweight spatial-index
stand-in. The implementer reported clean lint and type checks and 19
passing action-report tests.

Reviewed under the fresh round 3 request and lock.

## Loop 2

- Loop ID and round: `city-report-facts-2`, round 1 of at most 3
- Implementer: `bsc-implementer-4` (Claude), pane `wF:p9`; polls this file,
  append the verdict as `## Verdict, loop 2 round 1`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Expires (UTC): `2026-12-09T18:27Z`
- Base commit: `361fe152e0587c261c2f02986595d356d943c1d8` (the accepted loop 1
  commit on this branch); snapshot: `/tmp/bsc-review/city-report-facts-l2r1/`

## Handoff, loop 2 round 1

- Tier: Small
- Intended behavior: Geoff's decision (2026-12-09): one fatal or serious crash
  adds 1 to a corner's score, not 2, so one serious crash no longer outweighs
  two more crashes. `SEVERE_WEIGHT` 2.0 → 1.0; the facts' `rule` text reads
  the constant; `plans/city-reports.md` updated.
- Test: `test_a_serious_crash_does_not_outweigh_two_more_crashes` (4 crashes,
  0.2 typical beats 2 crashes with one serious; fails at weight 2, checked);
  the comment in `test_choose_rank_and_leave_out` updated (its order holds at
  either weight).
- Verification: `make lint`, `make typecheck` clean; `uv run pytest
  tests/test_actions.py` 20 passed. Both pilot cities re-run.
- Settled decisions (do not re-report): the weight itself is the user's choice.

## Verdict, loop 2 round 1

Loop `city-report-facts-2`. **Accepted.**

The staged scorer adds one point per fatal or serious-injury crash.
In the synthetic comparison, four crashes with 0.2 typical score 3.8
and beat two crashes with 0.1 typical and one serious crash, which
score 2.9. At weight two the order reverses. The same checks verified
that fatal and serious crashes each contribute, that a low-count
corner without a severe crash is excluded, and that the facts' rule
text matches the new weight. The implementer reported clean lint
and type checks and 20 passing action-report tests.
