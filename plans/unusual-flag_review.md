# Review: unusual-flag

## Current state

- Status: complete
- Next action: commit when the user says so
- Base commit: `12d106b`; snapshot: `/tmp/bsc-review/unusual-flag-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `unusual-flag-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-unusual-flag`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-04T23:06:14Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria: at walkbike-routes' request, the model's ranking files (`intersection_ranking.csv` and `.geojson`) carry two boolean columns so the route maps can draw the corners with unusually many crashes without copying the rule:
  - `unusual`: true for exactly the corners the city page and crash map list (`report.ranking.unusual` on the same file): two or more bike crashes, chance of 0.9 or more, and, when the ranking has a city limit, inside it or on its line.
  - `unusual_very_likely`: listed and chance of 0.95 or more (the site's "very likely more than chance").
  - Both empty (NA) for the hand-built blend, which has no background.
  - The rule is applied to the rounded chance the file records, so a reader of the file gets the same corners as the report.
  - `VERY_LIKELY` (0.95) moves from `report/ranking.py` to `model/crash_history.py` beside `UNUSUAL_CHANCE`; the report imports it.
- Changed areas and affected producers and consumers: `model/ranking.py` (`COLUMNS`, new `flags`, `build`), `model/crash_history.py`, `report/ranking.py` (constant only), `docs/guide.md` (column table), `tests/test_ranking.py`. Consumers: walkbike-routes reads the geojson; `report.ranking` still applies its own rule (older files lack the columns).
- Pattern inventory: the in-city rule exists once, in `report.ranking._in_city`; `flags` repeats it for the in-memory table, and the command test checks the two agree on a written file.
- Verification: `make check` | staged tree on base | lint, mypy clean, 861 passed | slow tests deselected | bsc-implementer-2.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | flags match the report's list on a written file | command test | caught | synthetic city |
  | outside the city, not on the line | `test_the_flags_follow_the_rule_inside_the_city_and_on_its_line` | caught | |
  | no city limit | same | caught | |
  | blend | same, and the forced child ranking | caught | NA in csv and geojson |
  | chance exactly 0.9, one crash, 0.89 | same | caught | |

- Settled decisions (do not re-report): property names are walkbike's proposal; the report keeps computing its own list so older ranking files still work.
- Known limitations and out of scope: the four cities' ranking files are regenerated after merge.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Review, round 1 of 3

Loop `unusual-flag-1`. **Verdict for round 1: Accepted.**

No correctness findings. The staged build computes both flags after rounding the recorded probability. The report still derives its list from the original fields, preserving support for older CSVs.

An independent synthetic write/read check passed for a bounded city, a ranking without a city limit, and a blend. It verified agreement with the report across the thresholds and city boundary, JSON booleans for fitted rankings, and empty CSV fields and JSON nulls for the blend. The implementer reported 861 passing tests from `make check`.
