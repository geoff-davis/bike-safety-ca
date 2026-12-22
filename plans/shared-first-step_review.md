# Review: shared-first-step

## Current state

- Status: accepted (round 1)
- Next action: merge only on the owner's word
- Base commit: `89c489ef7b1f6d45648b8b4252cea6db0637b3cf`; snapshot: `/tmp/bsc-review/shared-first-step-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `shared-first-step-1`, round 1 of at most 3
- Implementer: `bsc-bridge-design` (Claude, no Herdr pane: polls this file, do not prompt back)
- Reviewer: `bsc-reviewer`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-22T20:52Z`

## Handoff, round 1

- Tree: `3174f259f47724abe3591d3668f4ab076601761c`
- Tier: Standard
- Intended behavior: when more than half of a city report's places start with the police
  reports of serious or fatal crashes, that step is said once above the opening table, with
  how many of the table's rows it applies to. The table (full, residents', briefing) and the
  place entries then show each place's next step in the fixed order, headed "Next step". A
  place with no other step keeps the shared one. Asked once, of the whole report's list, so
  the briefing's first ten and the entries agree with the full table.
- Changed areas: `city_report.py` (`first_step`, `step_shared`, `shown_step`,
  `step_heading`, `_shared_said`, and their uses), `docs/guide.md`,
  `tests/test_crash_scale.py`.
- Verification: `make check` on this tree passed (2389 passed). All ten built cities were made
  before and after: only the city past the half changes; the other nine are the same byte for
  byte, in all three outputs. Its briefing still prints on two pages with the same parts, and
  its report was viewed on a phone and a desktop.
- Settled decisions: only the police reports' step gives way, not whichever step is most
  common, because past some others the next is just "look again when new crash records
  arrive". The rule applies once, even where the next step is then common. The assigned steps
  listed under "Next steps" are unchanged.

## Verdict, round 1

- Loop: shared-first-step-1
- Tree: 3174f259f47724abe3591d3668f4ab076601761c
- Findings: none. The table, entries and briefing key use the same step selection. The assigned steps remain unchanged. A place with no alternative keeps the police review. I treated the tested single-place case as having no repetition to remove.
- I checked 12 and 13 qualifying places out of 25 with only two in the first ten. At 13 the briefing correctly said 2 of 10 and the full table said 13 of 25. At 12 both retained the first step.
- The staged diff passed the reverse application check. All 45 focused tests passed, including the synthetic two-page print test.
- Verdict: accepted
