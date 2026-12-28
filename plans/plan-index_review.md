# Review: plan-index

## Current state

- Status: complete
- Next action: none (accepted; the user decides on the merge)
- Base commit: `7c33c2b`; snapshot: `/tmp/bsc-review/plan-index-1-r1/`
- Open findings: none
- Decisions needed from the user: the merge

## Loop

- Loop ID and round: `plan-index-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-plan-index`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-28T03:51:29Z`

## Handoff, round 1

- Tree: `e3ec236b63a44fcff71f7b62f44f886b6f824043`
- Tier: Standard
- Intended behavior: pages call only a plan's own projects the city's plan. Items read before
  2026-12-27 do not say what they are and are judged by their heading, and some headings
  mislead: a network index lists streets it leaves as they are, an appendix can be another
  group's, a review tells of other agencies' plans. `config/plans/plan_corrections.yaml`
  says what such a list, or some of its rows, is; `plan_items.corrected` sets the item's
  `what` from it, and `build.plan_lines` (corner pages and reports) applies it before the
  match. It also puts back two lists the heading rule dropped (Los Altos's regional
  connectors, five Sunnyvale changes staff took into the plan).
- Changed areas: `plan_items.py` (`CORRECTIONS`, `_where`, `corrected`), `site/build.py`
  (`plan_lines`), the new config file, `docs/guide.md`, `tests/test_plan_items.py`.
- Verification: `make check` | staged tree apart from this file | 3,093 passed, 1 skipped, exit 0 | run by
  bsc-implementer. On the real saved plans, for every item shown on a corner page or in a
  report: 31 go (San Francisco 25, Cupertino 5, Palo Alto 1), one comes in (Sunnyvale), no
  other changes. Every entry in the file matches saved items.
- Settled decisions (do not re-report): plans are not read again (it costs money). A row that
  fits no saved item is not an error, since a new read of a plan says what each item is.
  Rows match on the page, street and limits as saved, exactly. A street listed twice in the
  index, once changed and once not, is kept. Borregas Avenue in Sunnyvale stays out: staff
  took in three of its intersections, not the length the item gives.
- Known limitations and out of scope: the plans themselves are under `data/` and cannot be
  shown to the reviewer; the page checks behind each entry are the implementer's. No report
  is rebuilt and nothing is published here.

## Verdict, plan-index-1, round 1

- Tree: e3ec236b63a44fcff71f7b62f44f886b6f824043
- Findings: None. Both corner pages and reports apply the city's corrections before matching. Checked all 102 configured heading or row matches and verified that explicit item classifications take precedence.
- Verification: The reverse diff check passed. All 268 tests in test_plan_items.py, test_actions.py and test_corner_parts.py passed, including the print test rerun outside the sandbox after Chrome stopped with SIGTRAP. The source plan pages and counts from real saved items were outside review scope.
- Verdict: accepted
