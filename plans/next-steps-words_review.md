# Review: next-steps-words

## Current state

- Status: complete
- Next action: commit, open the PR, merge when green
- Base commit: `1c2d8ea5d94db10acd5f35308edc941fd3af041a`; snapshot: `/tmp/bsc-review/next-steps-words-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `next-steps-words-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-next-steps-words`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-15T18:03:19Z`

## Handoff, round 1

- Tree: `7412916e9970b4a30971340f96478e5b5bdc64b7`
- Tier: Small
- Intended behavior and acceptance criteria:
  - Geoff (2026-12-15) found "The next steps say where to start asking
    questions. They are not designs." stilted and approved this wording: "The
    suggested next steps are questions to ask, not designs. What each place
    needs is for the city's engineers to decide."
  - The line changes in both the full report's limits (`_limits`) and the
    briefing's (`_brief_limits`). The full report said "What an intersection
    needs"; both now say "What each place needs", since a place can be a group
    of intersections along a street.
  - The residents' report (`advocate_report.py`) reuses `_limits` but has no
    next-steps section, so the old line pointed at nothing there. The new
    wording contains "uggested next steps", which an existing test forbids on
    that page. `_limits` gains `steps: bool = True`, and the residents' page
    passes `steps=False`, which drops the line there.
- Changed areas: `src/bike_safety_ca/site/city_report.py` (`_limits`,
  `_brief_limits`), `src/bike_safety_ca/site/advocate_report.py` (one call),
  `tests/test_actions.py` (two assertions).
- Pattern inventory: `git grep "start asking questions"` finds no other
  occurrence in `src`, `tests` or `docs`.
- Verification: `make check` | staged tree above | 1982 passed | slow tests
  deselected | bsc-implementer-5
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | `steps` True (staff report) | `test_a_report_without_places_to_watch_does_not_point_to_them` (new assertion on `full`) | caught | |
  | `steps` False (residents' report) | `test_residents_report_lists_the_staff_reports_places_with_their_counts` (new `"next steps" not in page`) | caught | |
  | Briefing wording | same test as the first row (assertion on `brief`) | caught | |

- Settled decisions (do not re-report): the wording is Geoff's choice.
- Known limitations and out of scope: none.

## Verdict, next-steps-words-1, round 1

- No blocking findings. I rendered all three reports with synthetic facts. The complete approved wording appears once in the full report and once in the briefing. The residents’ report contains no reference to next steps.
- All 136 tests in test_actions passed, including the two-page print check. The staged diff and independently computed tree hash matched the snapshot.
- Verdict: accepted
