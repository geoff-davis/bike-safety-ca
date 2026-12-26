# Review: walking-model

## Current state

- Status: complete, accepted in round 3
- Next action: none (open the pull request; the user decides on merging)
- Base commit: `e468d6b481130784c9332c48943d6aa75076694a`; snapshot: `/tmp/bsc-review/walking-model-r3/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `walking-model-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-walking-map`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-26T16:31:14Z`

## Handoff, round 1

- Tree: `1db736d658c96116c40caacf201b2aea0783d0a9`
- Tier: Standard
- Intended behavior and acceptance criteria:
  - `python -m bike_safety_ca.model --walking` ranks a city's corners by pedestrian crashes, with
    two extra model terms (shops and services within 200 m, bus stops within 100 m) from the table
    `python -m bike_safety_ca.model.nearby` makes from an OpenStreetMap extract.
  - Off by default (`walking: true` in the city's settings, Oakland only). With it off, every bike
    output is unchanged, byte for byte.
  - The model is the version validated before this change; Oakland's lists must equal those.
  - The docs page gives the validation plainly: level with the bike model for ranking, better
    similar-corner figure, slightly weaker on fatal and severe crashes, not risk per person.
- Changed areas and affected producers and consumers: `config.walking`; `groups.group_crashes/load`
  and `holdout.placed` take `walking`; new `model/nearby.py`; `model/ranking.rank/write/describe`
  and the command; `crash_history.rank_intersections(more=)`; docs and tests. The reports, maps and
  site are untouched: the Oakland map with a Biking/Walking switch is the next, stacked change.
- Verification: `make check` | the staged tree | 2,886 passed, 1 skipped (needs Oakland's tables)
  | run by the implementer. The skipped test passed when pointed at the tables
  (`BIKE_SAFETY_DATA`). One-off: the bike ranking's CSV and GeoJSON from this tree and from the base
  commit are byte-identical for Oakland, Palo Alto and Berkeley; Oakland's walking ranking
  equals the validated one in every row and column but `shared_with` (which the validated run left
  empty), with 123 stand-outs; the in-package table of what is nearby equals the validated one.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | pedestrian groups by the pedestrian's age; bike crash without one is Other | `test_walking_groups_follow_the_youngest_pedestrian` | caught | |
  | distance limits, services list, building outlines | `test_stops_and_places_are_counted_within_their_distances` | caught | made-up map file |
  | table for other corners refused | `test_a_table_made_for_other_corners_is_refused` | caught | |
  | not allowed, with children, no table, too few crashes | `test_a_walking_ranking_is_refused_...` | caught | |
  | walking file names and columns | `test_the_walking_ranking_counts_pedestrians_...` | caught | |

- Settled decisions (do not re-report): the terms, distances and list of services were fixed and
  validated and are not up for change here; the walking table keeps "bike" column names in memory
  and says "pedestrian" in its files; the Oakland test holds hashes only, no corner or record.
- Known limitations and out of scope: the validation scripts are not in the repository (the page
  says so); no children's walking ranking; the map.

## Verdict, walking-model-1, round 1

- Tree: 1db736d658c96116c40caacf201b2aea0783d0a9
- WM-01 (confirmed, blocking) — src/crash_corners/crash_history.py:495 and src/bike_safety_ca/model/ranking.py:248, 262–265, 302–315. Run --walking --force with 80 pedestrian crashes and a valid nearby table. The fallback reason says “80 bike crashes, fewer than 100” even if there are no bicycle crashes. The terminal contradicts its own pedestrian total and the CSV and GeoJSON put that incorrect count in fallback_reason on every row. Use a pedestrian-specific reason for walking in both the summary and the table, preserving the bike wording. Cover the forced branch.
- WM-02 (confirmed, blocking test regression) — tests/test_walking_model.py:209–215. An existing Oakland processed folder with matching crash and party tables but no nearby.parquet (a bike-only setup) raises FileNotFoundError during make check. The optional test skips only when the directory is absent or a digest differs. Check for missing inputs before reading them and skip an incomplete fixture. Keep the list assertions for the complete matching fixture.
- The staged diff passed the reverse application check. I reproduced both failures with isolated snapshot functions and synthetic inputs, including a simulated missing file. I reviewed the grouping, distance calculation, term insertion and bike defaults. I did not run the full suite or access the Oakland tables. The validation figures and Oakland list equality rely on the implementer's checks.
- Verdict: changes required

## Handoff, round 2

- Tree: `94320b01ab5ec057316c974fda944ba22b31ab9d`
- Snapshot: `/tmp/bsc-review/walking-model-r2/`
- WM-01 fixed: the reason is worded for pedestrians in `ranking.rank`, for the file, the summary
  and `describe`; `test_a_walking_ranking_is_refused_...` forces the blend and checks both.
- WM-02 fixed: the Oakland test skips unless every table it needs is there.
- Verification: `make lint`, `make typecheck`, and `tests/test_walking_model.py`,
  `tests/test_ranking.py`, `tests/test_groups.py` | the staged tree | pass, with Oakland's tables
  (its lists still the validated ones) | run by the implementer. Full `make check` before the commit.
- Please head the verdict `## Review, round 2`.

## Review, round 2

- Tree: 94320b01ab5ec057316c974fda944ba22b31ab9d
- WM-01 verified fixed. The 80-crash probe now says “80 pedestrian crashes” in walking mode and preserves “80 bike crashes” in bike mode. The table and terminal use the same corrected reason.
- WM-02 (confirmed, still blocking) — tests/test_walking_model.py:200–206, 219–224 and src/bike_safety_ca/model/ranking.py:80–99. A missing nearby.parquet now skips as intended. But with all four fingerprinted files present and matching, omit either boundaries/area_26910.parquet or boundaries/city_limit_26910.parquet. The optional test passes the file guard and ranking.inputs raises RankingError, failing the suite on an incomplete fixture. Include both required outlines in the presence check before reading the fingerprints. Preserve the assertions on complete fixtures.
- The staged diff passed the reverse application check. I exercised the changed logic with synthetic paths and simulated matching digests, without accessing real records or running the full suite.
- Verdict: changes required

## Handoff, round 3

- Tree: `bba648bd2262ef348aee4cb10ba18bf00b4d7c41`
- Snapshot: `/tmp/bsc-review/walking-model-r3/`
- WM-02 fixed: both outlines are among the files the Oakland test must find, and are fingerprinted
  with the rest, so `TABLES` is now every file `ranking.inputs` and `rank` read. Run against a
  folder with the city limit missing, the test skips; with all of them it passes.
- Verification: `make lint`, `make typecheck`, `tests/test_walking_model.py` | the staged tree | pass
  | run by the implementer. Only that test file changed since round 2.

## Review, round 3

- Tree: bba648bd2262ef348aee4cb10ba18bf00b4d7c41
- WM-02 verified fixed. Both boundary files now participate in the presence and fingerprint checks. With simulated inputs, each of the six missing files caused a skip before any reads, and each mismatched fingerprint caused a skip. A complete simulated fixture reached the list assertions and a count of 122 instead of 123 failed as expected.
- WM-01 remains fixed. No open findings. The staged diff passed the reverse application check. I did not access Oakland records or rerun the full suite. The real list comparison is from the implementer's verification.
- Verdict: accepted
