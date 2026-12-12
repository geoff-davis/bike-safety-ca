# Review: remap-1212

## Current state

- Status: complete (accepted, round 1)
- Next action: pull request; merge waits for Geoff
- Base commit: `febd964`; snapshot: `/tmp/bsc-review/remap-1212-r1/`
- Open findings: none
- Decisions needed from the user: merging waits for Geoff's word

## Loop

- Loop ID and round: `remap-1212-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `../bike-safety-ca-remap`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-12T10:03:56Z`

## Handoff, round 1

- Tree: `1c76f8ac9301c6471edcf114002b90c183ca51c9`
- Tier: Small
- Intended behavior and acceptance criteria:
  - `site/cities.yaml` only. Every city's `folder` moves from `output/<p>_r3_2026-12-11` to `output/<p>_r3_2026-12-12` (22 cities). The new folders are copies of the old ones with the crash map step re-run from main `febd964` (`report ... --ranking <folder>/ranking/intersection_ranking.csv --pdf map`, no refit), so the baked crash maps carry #293, #295 and #297; Los Altos also took `--facts` from its city report, so its `corner-1..5.pdf` show the report's five places (#300).
  - Every route study moves from `<study>_2026-12-09h/site` to walkbike-routes' `<study>_2026-12-11/site` (13 studies: Berkeley, Cupertino, Los Altos 2, Menlo Park, Mountain View 2, Oakland, Palo Alto, Redwood City, SF stations, San Mateo, Sunnyvale).
  - Nothing else changes: same cities, same configs, same study list.
- Changed areas and affected producers and consumers: the site build and `python -m bike_safety_ca.actions` read these paths; neither changes.
- Pattern inventory: 22 `folder:` lines, 13 `routes:` entries; `grep -c _r3_2026-12-11` and `grep -c 2026-12-09h` in the file are both 0.
- Verification: see "Checks" below.
- Settled decisions (do not re-report):
  - Mountain View Caltrain (`mountain_view_caltrain_2026-12-11`) is not added; adding a study is out of scope, as in `plans/routes-09h_review.md`.
  - The output folders are not in the repository (see AGENTS.md "Data"); the reviewer does not open them. Results from them are given below as counts only.
  - Publishing waits for Geoff.
- Known limitations and out of scope: the new route exports change Mountain View's route findings (downtown study's data changed); that is the purpose of the switch, not a defect.

### Checks

- `make check` on the staged change: lint, types, 1839 tests passed (`febd964` + this diff), run by bsc-implementer-4.
- Map re-run: 22 of 22 cities finished with no failure. Every new `crash_movement_map.html` differs from its Dec 11 copy and carries #295's Layers menu (`class="lyr"`), which none of the Dec 11 maps has.
- Los Altos `printed_places.json` lists corner-1..5 as the report's five places, in order.
- Site build from this branch with `--reports`: 54 pages, exit 0. 22 of 22 city crash maps in the built site carry the Layers menu. The Los Altos page offers the five corner PDFs under the report's place names.
- Headless Chromium against the built site, for each of the 22 maps: phone width (390 px), print media, and opened from a shared link (`#view=rank`). No page or console errors, other than map tile loads.
- City reports (`python -m bike_safety_ca.actions` for los-altos, mountain-view, palo-alto with this cities.yaml):
  - Los Altos and Palo Alto: facts unchanged. Their route exports' `site.json` and map data are the same; only the page presentation changed.
  - Mountain View: route findings changed, from the downtown study's new `site.json`.
  - No change to the "heavily used by children" badges or route map links in any of the three.
  - Every route map link in the three reports resolves to a file in the built site.

## Verdict, remap-1212-1, round 1

The YAML diff changes exactly 22 city folder dates and 13 route export dates. The production site loader resolved the staged paths with synthetic folder availability, and the actions CLI selected the same city inputs. The reverse staged-diff check and all 542 targeted site, actions, and movement-page tests passed.

The handoff's `#view=rank` smoke check exercises the default map view. In the snapshot's synthetic map harness, `?view=risk` opened the risk view, and `?crash=k3` opened the named crash. Verification of the new folders and built site comes from the implementer's checks in this handoff.

- Verdict: accepted
