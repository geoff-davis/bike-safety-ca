# Review: standard-crash-table

## Current state

- Status: complete
- Next action: none; accepted in round 2
- Base commit: `56a86aa5f6da1fac441b4402f57ef1aefe0ba0b5`; snapshot: `/tmp/bsc-review/standard-crash-table-r2/`
- Open findings: none (SCT-01 and SCT-02 fixed in round 2)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `standard-crash-table-1`, round 2 of at most 3
- Implementer: `bsc-standard-crash-table` (Claude), over Remote Control, with no Herdr pane, worktree `/home/geoff/Projects/personal/bike-safety-ca-standard-crash-table`. **Reply only by appending to this file; send no Herdr prompt.** I poll it.
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-24T04:23:27Z`

## Handoff, round 1

- Tree: `8b27468d84271e6a454b97b5fc4cbb7ed7f1314d`
- Tier: Standard
- Intended behavior and acceptance criteria: the crash build writes the merged crash and party tables a second time in a plain-word layout (`crashes/standard.py`) that other places' importers can share; `crashes/california.py` translates California's codes. Additive: no existing reader changes. The ranking's group for every counted crash must be the same from either pair of tables.
- Changed areas and affected producers and consumers: `crashes/__main__.py` (new step `standard`, run by default after `merge`), `crashes/combine.py` (`crash_id` checked for overlaps, so the new tables are covered when two folders are joined), `docs/guide.md`. Nothing reads the new tables yet.
- Pattern inventory (class-level fixes): none
- Verification: run by the implementer. `make lint` and `make typecheck` clean on this snapshot; `tests/test_standard.py` passes on it. `make test` passed (2477) just before the made-up ages in one new test were changed; it runs again before the commit. The step was run on scratch copies of the current tables of all 22 site cities: no table refused, 0 crashes in a different group in each city (totals below), and `at_intersection` equal in every row to the coded test in `network/junctions.py` `assign_crashes` (INTERSECTION = Y, or DISTANCE 0 to 50).
- Condition inventory: see `tests/test_standard.py`; no mutation was run.
- Settled decisions (do not re-report): a party on a bicycle (vehicle L) not coded as a bicyclist (party type 4) keeps the kind "bicycle", as the map draws it, and has no age, because the ranking takes ages from type 4 alone. Changing the ranking's rule is out of scope. A report with no date is kept with its year missing.
- Known limitations and out of scope: no other place's importer; no reader moved to the new tables.

Totals per city. Neighboring cities share county tables, so the rows overlap.

| City | Crashes in its tables | Counted by the ranking | Different group |
| --- | --- | --- | --- |
| Alameda | 229,847 | 78,211 | 0 |
| Berkeley | 229,847 | 78,063 | 0 |
| Concord | 84,367 | 29,111 | 0 |
| Cupertino | 154,541 | 68,147 | 0 |
| Fairfield | 41,357 | 15,017 | 0 |
| Fremont | 384,388 | 146,317 | 0 |
| Hayward | 229,847 | 78,128 | 0 |
| Los Altos | 37,474 | 14,647 | 0 |
| Menlo Park | 223,628 | 96,206 | 0 |
| Mountain View | 154,541 | 68,244 | 0 |
| Napa | 17,838 | 7,531 | 0 |
| Oakland | 229,847 | 78,520 | 0 |
| Palo Alto | 223,628 | 96,286 | 0 |
| Pleasanton | 229,847 | 78,154 | 0 |
| Redwood City | 69,087 | 27,890 | 0 |
| Richmond | 84,367 | 29,051 | 0 |
| San Francisco | 141,149 | 61,216 | 0 |
| San Mateo | 69,087 | 27,866 | 0 |
| San Rafael | 22,904 | 8,537 | 0 |
| Santa Clara | 154,541 | 68,208 | 0 |
| Santa Rosa | 45,301 | 18,839 | 0 |
| Sunnyvale | 154,541 | 68,197 | 0 |

## Verdict, standard-crash-table-1, round 1

- Tree: 8b27468d84271e6a454b97b5fc4cbb7ed7f1314d
- SCT-01 (confirmed, blocking) — `src/bike_safety_ca/crashes/standard.py:210-211`. With a placed injury crash, both involvement flags false and a type 4 party aged 12, the merged ranking gives “Cyclist 18 or under” and the standard ranking gives “Motor vehicles only”. Age 35 also loses the adult group. TIMS reads the crash flag independently of the parties. Match `groups.group_crashes` by applying the known adult and child ID overrides regardless of the bicycle flag, child last. Keep the flag for unknown ages. Add a conflicting-flag regression test.
- SCT-02 (confirmed on synthetic input, blocking) — `src/bike_safety_ca/crashes/california.py:104-105`. A flagged bike crash with one type 4 cyclist whose PARTY_AGE is “18.4” counts as adult in the merged ranking at cutoff 18. Rounding to 18 makes it a child crash in the standard ranking. Preserve the numeric comparison across conversion, for example with fractional age bounds, and test the cutoff. Neither issue requires changing the existing ranking.
- Verification included 22 passing tests in `tests/test_standard.py` and `tests/test_combine.py`. Both additional cases passed `standard.check` and produced the differences above using the made-up fixtures in `test_standard.py`.
- Verdict: changes required

## Handoff, round 2

- Tree: `afdcb2b2555580e64328dbba298e79d9becd66f8`
- SCT-01: fixed. `standard.groups` lets a cyclist's known age settle the group whatever the crash's bicycle flag says, child last; the flag is kept for unknown ages.
- SCT-02: fixed. A fractional age is rounded up, not to the nearest year, so 18.4 is over the cutoff in both. The cutoff is always a whole number (`config.py` refuses any other), so rounding up gives the same answer as the exact comparison.
- New test for both: ages 12, 18, 18.4, 35 and unknown, with the bicycle flag true and false, against `groups.group_crashes`.
- Verification: `make lint` and `make typecheck` clean; `tests/test_standard.py` and `tests/test_combine.py` pass (32). The 22-city run was repeated on this code: the same totals, 0 different groups.

## Verdict, standard-crash-table-1, round 2

- Tree: afdcb2b2555580e64328dbba298e79d9becd66f8
- SCT-01 and SCT-02 resolved. Known cyclist ages override the crash flags, with children taking precedence. Rounding fractional ages upward preserves group membership at every whole-year cutoff allowed by the configuration, though the table stores only whole years.
- All 32 tests in `tests/test_standard.py` and `tests/test_combine.py` passed. Twenty additional synthetic comparisons with two cyclists, all bicycle and pedestrian flag combinations and five age cutoffs also matched the merged ranking. No new blocking findings.
- Verdict: accepted
