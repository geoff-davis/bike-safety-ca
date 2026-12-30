# Review: report-order

## Current state

- Status: complete
- Next action: none (report-order-2 accepted in round 1)
- Base commit: `83a21b6ce50cb730fbf755138f4c6a2e0541f481` (main, with 610 and 611); snapshot: `/tmp/bsc-review/report-order-r3/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `report-order-1`, round 2 of at most 3
- Implementer: `bsc-violations` (Claude), worktree `/home/geoff/Projects/personal/bike-safety-ca-reportorder`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only. No prompt to the implementer: the verdict
  in this file is polled.
- Expires (UTC): `2026-12-30T07:39:11Z`

## Handoff, round 1

- Tree: `300104ee458c174a64ca03844c72eba7619d11ec`
- Tier: Standard
- Intended behavior and acceptance criteria: the rest of the new order of a city's private
  biking reports (the owner's request of 2026-12-29).
  - Full report: findings, "What could help", next steps, then the places. The next steps were
    after the opening table; the table is now under a heading that says it is for biking.
  - The opening table has only the number, name and crashes. The cards right after it have the
    students, plan pages and next step, as before. The briefing has no cards, so its table
    keeps every column.
  - "Hard to explain by chance" is off the cards. Time of day is no longer a shared pattern
    (`actions/facts.py`); darkness still is.
  - One figure for each risky corner, the one over the record's years. Why the site's list has
    another is said once for the list, and not where no figure differs.
  - One new line in the findings box, of both the full and the residents' report: how many of
    the listed places' crashes had a child cyclist, where that is a third or more. It
    gives the numbers of the places for the schools' Safe Routes to School team (round 2).
  - The residents' table gets its own heading, for biking.
- Changed areas: `actions/facts.py` (`patterns`), `site/city_report.py` (`body`,
  `places_table`, `_shared_said`, `_risk_estimate`, `_per_said`, `children_said`),
  `site/advocate_report.py`, tests.
- Verification: `make check` | this tree but for this file | 3521 passed, 1 skipped | run by the
  implementer. All ten cities' reports were built from the real tables: no repeated ids, no
  link within a page without its target. Briefings stay at two pages.
- Changed expectations in `tests/test_crash_scale.py`: the tests of the table's plan and first
  step columns now build the briefing's table, the only one that has them, so they expect its
  short step names and its one plan reference.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | The report's table without, the briefing's with, the extra columns | tests/test_crash_scale.py | caught | |
  | The step most places share, worded for cards or table | tests/test_crash_scale.py | caught | |
  | Order of the report's parts | tests/test_report_align.py | caught | |
  | Time of day out, darkness in | tests/test_actions.py | caught | |

- Settled decisions (do not re-report):
  - The city's briefing keeps its table and its two pages.
  - These reports are on biking; the walking lines in "What could help" are the city page's.
  - What the cards no longer say about chance is in the methods page and the list's own fold.

## Findings and rounds

## Verdict, report-order-1, round 1

- Tree: 300104ee458c174a64ca03844c72eba7619d11ec
- RO-01 (confirmed, blocking) — `site/city_report.py:3603–3604` uses the filtered, rounded shares from `actions/facts.py:1481–1511`. With one child crash among three crashes at each of three intersections, the stored share is 0.333, below 1/3, so the finding disappears at exactly the required threshold. With all three child crashes at one of those intersections, the shared-pattern filter drops the trait altogether. Count child crashes across listed places independently of that filter and compare integers (three times the child count against the total, with a positive total). Test both distributions using generated counts.
- RO-02 (confirmed, blocking) — `site/advocate_report.py:390` and `site/city_report.py:3605–3615` promise that the next steps say which places to bring to the Safe Routes team based only on a step in the underlying facts. Residents have no suggested-steps section. With a 40% child share and both pattern review and Safe Routes assigned to the same place, its card shows pattern review and the only mention of the team is the pointer itself. In the staff report, four qualifying places out of five also render as “4 of the 5 places” without identifying them (`_steps.what`). Only promise specific places when the rendered report identifies them, or give the relevant place numbers directly. Cover both cases.
- Verification: Reverse patch check passed. All 220 tests across test_actions.py, test_crash_scale.py, test_report_align.py and test_report_edits.py passed, including four Chrome tests run separately outside the sandbox. I used synthetic cases and did not rebuild real reports.
- Verdict: changes required

## Handoff, round 2

- Tree: `376206a332f1fe32862d6b58e3a09cc588003230`
- RO-01, fixed: `children_said` adds up each entry's own `child_crashes` and `bike_crashes` and
  compares whole numbers (three times the children against the total). It no longer reads the
  shared patterns. Tested with one child crash at each of three places, and with three at one.
- RO-02, fixed: the line gives the places' numbers itself ("Places 1 and 3 to 11 are on estimated
  busy school routes: bring them to ..."), from the Safe Routes step's own places, in both
  reports. The words "The next steps say which places" are gone. Tested with one place, two and a
  run, with a place that also has another step, and with no place.
- Verification: `make lint`, `make typecheck`, and `tests/test_crash_scale.py`,
  `tests/test_actions.py`, `tests/test_report_align.py`, `tests/test_report_edits.py` pass. The
  ten cities' reports were rebuilt: the same five cities have the line, with the same counts.

## Verdict, report-order-1, round 2

- Tree: 376206a332f1fe32862d6b58e3a09cc588003230
- RO-01 resolved. The threshold uses whole crash counts from the entries and includes exactly one third regardless of how the crashes are distributed.
- RO-02 resolved. Both versions name the places directly from the Safe Routes step, including when another step takes priority on a card. No blocking findings remain.
- Verification: The reverse patch check and all 224 focused tests passed across test_actions.py, test_crash_scale.py, test_report_align.py and test_report_edits.py, including four Chrome tests run separately. I also checked the one-third boundary and place numbers with synthetic staff and residents' facts. I did not rebuild real reports.
- Verdict: accepted

## Handoff, report-order-2, round 1 (at most 3)

- Tree: `2fb9ebafbc0a798fdeecf2cf4c2fa45b3eeaaf31`
- Why again: pull request 611, which this was built on, merged to main as one squashed commit,
  after 610 (the tour decks). The branch took in 611's last commit, a clean merge that brought
  610, then main, whose files are the same as that commit's. Git saw the squashed commit as a
  conflict, so that second merge kept the branch's files.
- To check: `staged.diff` is this tree against main. It should be the change accepted in
  report-order-1 round 2 and nothing else: nothing of 610 or 611 undone.
- No line of this change was edited since that acceptance.
- Verification: `tests/test_crash_scale.py`, `tests/test_actions.py`,
  `tests/test_report_align.py`, `tests/test_deck.py`, `tests/test_deck_both.py`: 292 passed.

## Verdict, report-order-2, round 1

- Tree: 2fb9ebafbc0a798fdeecf2cf4c2fa45b3eeaaf31
- No blocking findings. The diff against main contains the previously reviewed report ordering, RO-01 and RO-02 fixes, related tests and the review record. I found no rollback of #610 or #611. The tour deck labels and the staff, residents' and briefing sections remain in place.
- Verification: The reverse patch check passed and all seven changed files matched the diff's resulting blob IDs. All 309 tests passed across test_actions.py, test_crash_scale.py, test_report_align.py, test_deck.py, test_deck_both.py and test_what_helps.py, including four Chrome tests run separately. I checked the supplied diff and snapshot without accessing merge parents or rebuilding real reports.
- Verdict: accepted
