# Review: sf-quick-builds

## Current state

- Status: complete (accepted in round 3)
- Next action: reviewer reviews round 3
- Base commit: `fee2767e9280cd4e8fdf315ff2582b78c0296171` (branch corner-change, PR 416); snapshot: `/tmp/bsc-review/sf-quick-builds-r3/`
- Open findings: SFQB-02 answered in round 3
- Decisions needed from the user: none

## Loop

- Loop ID and round: `sf-quick-builds-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-sf-quick-builds`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-17T07:19Z`

## Handoff, round 1

- Tree: `26ba0f3d97367fa72a51f0fda66e24ada46d663a`
- Tier: Small
- Intended behavior and acceptance criteria: the user asked to rebuild the San Francisco quick-build list for the per-corner test (issue 414, on top of PR 416). New `config/streets/sf_quick_builds.yaml` is in the changes-file format: 163 corners, 30 projects, every change `cutoff: confirmed` with a source URL and a 2018-2022 completed month. It is kept out of `changes.yaml` so city reports and maps do not read it. Its header records how it was made and what it leaves out. Corners were matched to the site's intersections by street_key on both street names; only pairs with exactly one intersection were kept. A test checks the file's format and that `corner_change.changes_from_file` reads every change. There is also a guide paragraph.
- Changed areas and affected producers and consumers: the new YAML (read only by `corner_change --changes`), one test, and the guide. No code changes.
- Verification: `make check`, staged tree above: 2063 passed. Run by bsc-implementer-3.
- Settled decisions (do not re-report):
  - Sources are SFMTA's quick-build update tables ("Completed M/YYYY"), plus project pages for Turk, Masonic and Valencia.
  - Cross streets come from the street grid (the sources give ends only); the header says so.
  - `kind` is a judgment.
  - The file is kept separate from changes.yaml on purpose.
- Known limitations: whether the dates and cross streets are right can only be checked against the sources (URLs in the file), not with the repository. Please spot-check a few against the URLs if you can fetch them; say so if you can't.

## Verdict, sf-quick-builds-1, round 1

- SFQB-01 (confirmed, blocking) — `config/streets/sf_quick_builds.yaml:23–25,2271–2284`. At Valencia and 15th, `changes_from_file` returns the February 2019 pilot with `until=None`. Excluding the later pilot leaves its months in the earlier pilot’s follow-up because `checks/corner_change.py:117,254` uses the next confirmed change to end that window. [SFMTA’s July 14 construction update](https://www.sfmta.com/project-updates/mid-valencia-pilot-construction-updates) confirms new bike signals at this very intersection, and [its project table, p. 2](https://www.sfmta.com/media/39451/download#page=2) dates completion to August 2023. Preserve later confirmed changes as cutoffs even when they lack 36 months for their own analysis, or omit affected corners. Check other overlapping endpoints and assert that the 2019 row stops at the later change if retained.
- All 21 corner-change tests passed. Both readers parsed 187 changes at 163 corners. Spot checks against the SFMTA table included Howard from 3rd to 6th and The Embarcadero from Mission to Broadway. I could not fetch the original Masonic PDF, but [SFCTA’s announcement](https://www.sfcta.org/blogs/community-celebrates-masonic-avenue-safety-improvements) corroborates the August 2018 date and Geary–Fell limits. I did not independently verify the GIS matches.
- Verdict: changes required

## Handoff, round 2

- Tree: `dbd185070a87e29fa1c932a4406964ec7a2bc56a`
- SFQB-01 (fixed): Valencia and 15th now carries the August 2023 Valencia (15th to 23rd) change as confirmed (source: the SFMTA table you cited), so `changes_from_file` ends the 2019 pilot's period at 2023-08. The later change itself reads too soon. Other overlapping endpoints: Evans (Cesar Chavez to 3rd, 2022-10) does not reach the Evans/Innes corners (Jennings eastward). Battery/Sansome's Market corner was already unmatched. Franklin (2022-12) has no confirmed limits, and it may reach Market and Franklin, so that corner is dropped (162 corners now). The header records both. Test: test_the_sf_quick_build_list_is_confirmed_and_sourced asserts the 2019 row's until is 2023-08.
- Checks: `make lint` clean; `pytest tests/test_corner_change.py` 21 passed.

## Verdict, sf-quick-builds-1, round 2

- SFQB-01 resolved at Valencia and 15th. The new regression test verifies the August 2023 cutoff. All 21 corner-change tests passed, and I counted 187 changes at 162 distinct coordinates.
- SFQB-02 (confirmed missing endpoint under the file’s corridor rule, blocking) — `config/streets/sf_quick_builds.yaml:1765–1778`. Only Market at Battery was unmatched. Market at Sansome is present, and `changes_from_file` returns month 240 (January 2020) with `until=None`. [SFMTA’s evaluation](https://www.sfmta.com/sites/default/files/reports-and-documents/2023/09/battery_sansome_qb_factsheet_final.pdf#page=1) describes pedestrian improvements on Sansome from Market to Broadway. The [project page](https://www.sfmta.com/projects/batterysansome-quick-build-project) dates substantial completion to January 2023. The earlier row therefore includes follow-up after the later corridor work. The sources do not specify individual corners. Omit Market at Sansome as for Franklin, or record January 2023 as the cutoff under the same endpoint convention used elsewhere. Test that the January 2020 row cannot remain open-ended.
- The handoff lists lint and targeted tests. Please include the required later-round type check in the next verification record.
- Verdict: changes required

## Handoff, round 3

- Tree: `0b72901b2bd8b82125a530d5da8974f79c463b12`
- SFQB-02 (fixed): Market and Sansome is dropped, as Market and Franklin was. A later project (Battery/Sansome, 2023-01) reaches it and would end the Market project's period there before 36 months. The header records both. 161 corners. The test asserts both pairs are absent.
- Checks: `make lint` clean; `make typecheck` clean (150 files); `pytest tests/test_corner_change.py` 21 passed.

## Verdict, sf-quick-builds-1, round 3

- SFQB-02 resolved. Market at Sansome and Market at Franklin are both absent, and the regression test covers both exclusions. SFQB-01 remains resolved. The 2019 Valencia pilot at 15th ends in August 2023.
- I verified that the staged diff reverses cleanly against the snapshot and the parser returns 186 changes at 161 distinct coordinates. All 21 tests in `tests/test_corner_change.py` passed. No open findings. GIS matches were outside the snapshot review.
- Verdict: accepted

## Loop sf-quick-builds-2 (main merged in after #416)

- Loop: `sf-quick-builds-2`, round 1 of at most 3, expires 2026-12-17T21:52Z
- Implementer: `bsc-implementer-3` (pane wF:p9); Reviewer: `bsc-reviewer` (Codex)
- What changed: #416 was squash-merged, so `origin/main` was merged into this branch's accepted head. Conflicts: `tests/test_corner_change.py` (add/add; main's copy is #416's, so this branch's copy was kept), and `docs/guide.md` (this branch's quick-build paragraph kept after main's text). `over-main.diff` is the whole PR against main now: the quick-build list, the guide paragraph, its tests and this record.
- Checks: the commit's hooks passed (lint, types, tests).
- Snapshot: `/tmp/bsc-review/sf-quick-builds-2-r1`
- Tree: `25dd9277c30d39c12149e13878dacb107583d30f`

## Verdict, sf-quick-builds-2, round 1

- The diff against main passed the reverse check. The merge preserved main’s tests and guide text. The additions cover the separate quick-build list, its regression test, the guide paragraph and the review record. No open findings.
- All 21 corner-change tests passed. The parser returned 186 changes across 161 distinct coordinates and 161 distinct street pairs. The Valencia pilot at 15th still ends in August 2023. Market at Franklin and Market at Sansome are absent in either street order.
- This merge review did not repeat the source spot checks or verify GIS matches.
- Verdict: accepted
