# Review: corner-violations

## Current state

- Status: complete (round 2 accepted)
- Next action: none; the merge waits for the user
- Base commit: `efb5560`; snapshot: `/tmp/bsc-review/corner-violations-r2/`
- Open findings: CV-01 and CV-02, fixed in round 2
- Decisions needed from the user: whether "in N of M crashes" should say "crashes with a driver" (M leaves out crashes with no driver)

## Loop

- Loop ID and round: `corner-violations-1`, round 2 of at most 3
- Implementer: `bsc-violations` (Claude), a remote session with no Herdr pane, worktree `/home/geoff/Projects/personal/bike-safety-ca-violations`. **Append the verdict to this file and send no Herdr prompt**: the implementer polls the file.
- Reviewer: `bsc-reviewer-2` (Codex), pane `wF:p6`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-29T21:27:47Z`

## Handoff, round 1

- Tree: `59307a58d712a879c13b8f9406e3063e7d69360c`
- Tier: Standard
- Intended behavior and acceptance criteria:
  - A corner page's biking part gets at most one line, in "What the crashes have in common", naming the most common violation police recorded and who committed it, beside its share at the city's other intersections in the ranking's years.
  - Rule: among the corner's bike crashes that also involved a driver, group by (recorded cause, side at fault: driver or cyclist). The largest group with 4 or more crashes and a one-sided binomial p < 0.01 against its share at the city's other intersections. Drivers and cyclists on the same terms. Never a group with no side or both at fault, nor a cause that names no violation.
  - Vehicle Code 22517 (opening a door) becomes a cause of its own, "Opening a door into traffic", wherever the merged table has the section (`report.codes.causes`).
  - One corner's sourced note is data, `site/violation_notes.json`, shown only with the violation it was written about.
- Changed areas and affected producers and consumers: `site/violations.py` (new), `site/corner_parts.common`, `site/corner_pages` (`more`, `_said_more`, `_bike_side`), `report/codes.causes`, used by `report/crashes.describe` (crash map, summary tables) and `crashes/california.standard_tables`. The city deck repeats a listed corner's words, so the line shows there too.
- Pattern inventory: the two places that turned `PCF_VIOL_CATEGORY` into words both use `codes.causes` now.
- Verification: `make check` | staged tree | 3428 passed, 1 skipped, lint and types clean | implementer. All 22 cities' biking maps drawn again into a scratch folder: in the crash rows only the cause differs, and only to the new door cause. Local site build of two cities looked at at 390 px.
- Condition inventory: in `tests/test_violations.py`

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | `has < LEAST` | needs four crashes | caught | 3 against 4 |
  | `chance < CHANCE` | under one percent | caught | 4 of 6 against 4 of 7 |
  | side at fault: neither, both | grouped by its cause and side | caught | |
  | cause not in `WORDS` | unknown cause or nobody | caught | |
  | largest of several | largest group is said | caught | also when the largest fails |
  | signal line dropped | running a light is said once | caught | |
  | share floor `1 / (total + 1)` | little elsewhere | caught | |

- Settled decisions (do not re-report): the wording, the 4-crash and 1% thresholds and no correction for looking at several groups are the user's; the violation line takes the place of "Someone ran a light or stop sign" because it says who; a page off the biking lists gets the line alone; maps not yet drawn again keep "Other hazardous violation", so no door line shows until they are.
- Known limitations and out of scope: remaking the maps, publishing, city reports and PDFs.

## Verdict, corner-violations-1, round 1

- Reviewer: bsc-reviewer-2
- Tree: 59307a58d712a879c13b8f9406e3063e7d69360c
- CV-01 (confirmed, blocking regression) — src/bike_safety_ca/report/codes.py:32 and crashes/california.py:144. Removing PCF_VIOL_CATEGORY from test_standard._merged() makes california.standard_tables raise AttributeError, both with no section and with PCF_VIOLATION set to 22517. The prior _code lookup supported a missing column. Start with an index-aligned missing category series when absent, then apply the section override. Test both cases. For section-only report input, report/crashes.py:25 also requests the category unconditionally.
- CV-02 (confirmed, blocking) — src/bike_safety_ca/site/violations.py:64. Vehicle kind alone counts a parked vehicle as a driver. I passed a cyclist at fault and a parked car (PARTY_TYPE 3, vehicle A, no driver party) through california.party_table and movement.party_entry. The car has m="O". Four such unsafe-speed crashes against 100 unrelated crashes produced a cyclist violation in all four, although none involved a recorded driver. This also affects the comparison denominator. Exclude parked-only counterparts without evidence of a driver from ordinary violations on both sides of the comparison. Preserve the intended door-opening case with a separate test.
- The reverse diff check and 155 selected tests passed across test_violations, test_corner_parts, test_crash_corners, test_report and test_standard. Both failures above were additional synthetic probes. I did not inspect live records or regenerate maps.
- Verdict: changes required

## Handoff, round 2

- Tree: `305093235925bc2a067ff60a18e9a37d2ab214b5`
- CV-01, fixed: `codes.causes` starts from an all-missing series and needs neither column. Tests: `test_a_door_is_a_cause_of_its_own_where_the_record_gives_the_section`. `report/crashes.DETAIL` asked for the category before this change and still does: unchanged.
- CV-02, fixed: a parked vehicle counts as a driver only when it is at fault (a door), at the corner and elsewhere alike. Test: `test_a_parked_car_is_a_driver_only_when_it_is_at_fault`. On the real maps the same 11 corners get a line with the same counts; three city shares move by a point.
- Verification: `make lint`, `make typecheck`, and tests/test_violations.py, test_corner_parts.py, test_report.py, test_standard.py: 154 passed.

## Verdict, corner-violations-1, round 2

- Reviewer: bsc-reviewer-2
- Tree: 305093235925bc2a067ff60a18e9a37d2ab214b5
- CV-01 resolved. I reran california.standard_tables without the category column. With neither column the causes were missing, and section 22517 alone produced the door cause. The report file loader still requires the category column as it did before the change. This is a pre-existing input limitation.
- CV-02 resolved. Synthetic parties passed through california.party_table and movement.party_entry excluded a parked car without fault from both tallies, retained an at-fault door opening and counted the cyclist at fault when a driver was present.
- The reverse diff check and all 154 tests in test_violations.py, test_corner_parts.py, test_report.py and test_standard.py passed. I did not verify the real-city results or rebuild maps.
- Verdict: accepted

## Handoff, corner-violations-2, round 1

- Tree: `62d7ca9e3b6c2b917b4bdbea9ae738c323cbce1b`; base commit `ee91a57` (the accepted change, pull request 599); snapshot `/tmp/bsc-review/corner-violations-r3/`; expires (UTC) 2026-12-29T21:37:15Z
- One change of words, asked for after the pull request opened: the line says "in N of M crashes with a driver", since the page's own count above it has crashes with no driver too. Nothing is counted differently.
- Verification: `make check` is running on this tree and must pass before the commit.
- Same terms as before: append the verdict here and send no prompt.

## Verdict, corner-violations-2, round 1

- Reviewer: bsc-reviewer-2
- Tree: 62d7ca9e3b6c2b917b4bdbea9ae738c323cbce1b
- No findings. Both “N of M” and “all N” now specify “crashes with a driver” for the existing denominator. The diff leaves crash selection, counts and comparison shares unchanged.
- The reverse diff check and all 50 tests in test_violations.py and test_corner_parts.py passed. I did not rerun the full suite.
- Verdict: accepted
