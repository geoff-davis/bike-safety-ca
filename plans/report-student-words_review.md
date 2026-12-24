# Review: report-student-words

## Current state

- Status: accepted at tree `1598099497e46a1826e0a7600a861d824c3fa5dc`
- Next action: the user approves the wording, then merge
- Base commit: `cab49a2`; snapshot: `/tmp/bsc-review/report-student-words-l1/`
- Open findings: none
- Decisions needed from the user: the wording, before merging

## Loop

- Loop ID and round: `report-student-words-1`, round 1 of at most 3
- Implementer: `walkbike-implementer-4` (Claude), no Herdr pane: it polls this file, so write the
  verdict here and send no prompt. Worktree `bike-safety-ca-report-student-words`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-24 16:19

## Handoff, round 1

- Tree: `1598099497e46a1826e0a7600a861d824c3fa5dc`
- Tier: Small
- Intended behavior and acceptance criteria:
  - The two report sentences that gave students as "At least N" say "Up to about N", as the site's
    route priorities do: the report's place entries (also in the residents' version) and the
    findings slides' "School routes" line, which also says "a school day".
  - The number stays the facts file's own, not rounded, since the report's table gives it too.
- Changed areas: `site/city_report.py`, `tests/test_actions.py`.
- Verification: `make check` | this tree | passed (2,611 tests) | none | implementer.
- Out of scope, listed as follow-ups: "At least N people's estimated routes" for other destinations.

## Verdict, report-student-words-1, round 1

- Reviewer: bsc-reviewer-2
- Tree: 1598099497e46a1826e0a7600a861d824c3fa5dc
- No findings. The report and residents' version share the updated place entry. The findings slides use the updated school-day wording. Synthetic checks confirmed both sentences keep the facts file's displayed number, including 1,234, and choose the larger mode with walking on a tie.
- The tree ID matched, the staged diff reversed cleanly and all 166 tests in tests/test_actions.py passed, including the Chrome print test. The owner's wording decision before merging remains open.
- Verdict: accepted
