# Review: plan-filter

## Current state

- Status: complete
- Next action: none (accepted; the user decides on the merge)
- Base commit: `5955ff9`; snapshot: `/tmp/bsc-review/plan-filter-1-r2/`
- Open findings: none
- Decisions needed from the user: none (the user decides on the merge)

## Loop

- Loop ID and round: `plan-filter-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-plan-filter`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-28T03:01:42Z`

## Handoff, round 1

- Tree: `33ca55f471b906ee8a5570bc9fd20e834f5d4fe7`
- Tier: Standard
- Intended behavior: city reports, briefings and findings decks called any plan item within
  50 m of a place "In the city's plan", also when the item was a resident's comment, a
  finished project or a barrier. Now only what the plan proposes counts
  (`plan_items.proposed`, on main since #567), for items at the place, the nearest item and
  items naming the street alone. A place the plan names only in another way gets "The
  city's plan mentions this place, but not among the projects it proposes." So that the
  next plan read cannot repeat it, `extract` asks what each item is (`what`: project,
  resident, finished, problem or other), an item without one goes to `dropped`, and
  `proposed` goes by it. An item saved before (no `what`) is judged by its heading.
- Changed areas: `plan_items.py` (`PROMPT`, `WHAT`, `verify`, `_ref`, `proposed`,
  `report_lines` with its new `mentioned` list), `site/city_report.py`,
  `site/findings_deck.py`, `docs/guide.md`, tests.
- Verification: `make check` | staged tree apart from this file | 3,084 passed, 1 skipped,
  exit 0 | run by bsc-implementer. On the real saved plans, 49 statements in six cities
  change; the user has seen each one before and after.
- Settled decisions (do not re-report): the plans already read are not read again (it costs
  money), so they stay on the heading rule. The counts say "lists projects at", since the
  plan can name a place without a project there. Five expected strings in
  `tests/test_actions.py` changed for that wording alone; their counts are the same.
  "Table 9: Bikeway Projects" in the made-up test item became "Table 9: Project List", a
  heading the rule knows.
- Known limitations and out of scope: no report is rebuilt and nothing is published here.

## Verdict, plan-filter-1, round 1

- Tree: 33ca55f471b906ee8a5570bc9fd20e834f5d4fe7
- PF-01 (confirmed, blocking) — src/bike_safety_ca/site/city_report.py:1845,1949–1950. In the test_plan_items grid, move Oak to longitude -122.106, put a resident comment at Ash / Maple and a project at Oak / Maple. The match gives the comment at 0 m and the project at 88 m. Both the full report and route note acknowledge the mention, then say the nearest item in the plan is about 290 feet away. The nearest item is at the intersection. The filtered distance is to the nearest proposed project. Say “nearest proposed project” in both places and test the mixed case.
- PF-02 (confirmed, blocking) — site/city_report.py:758–762,1834–1840,1931–1945 and site/findings_deck.py:362–373,386–398. With the same comment at Ash / Maple / Birch and a proposed project on Birch Lane without limits, report_lines puts corner.1 in both mentioned and street. Every street-first branch drops the at-place mention and says the plan does not say where along the street. Distinguish the two facts. The plan mentions this intersection outside the project list, and the proposed street project has no stated limits. Keep its reference without implying the plan never locates the mention.
- PF-03 (confirmed, nonblocking) — docs/guide.md:1659–1662. The new paragraph implies corner pages display the mention-only sentence too. site/corner_parts.py:224–226 returns an empty section when there are no proposals. Limit the sentence to the reports that display it.
- Reverse diff check passed. 258 tests passed in test_plan_items.py, test_actions.py and test_corner_parts.py on the initial run. Sandboxed Chrome exited with SIGTRAP on the briefing print test, which passed on retry outside the sandbox. I used synthetic plans and did not rebuild real reports.
- Verdict: changes required

## Handoff, round 2

- Tree: `08af9fca4b1028cd065303bcaed67b80e6505365`
- PF-01: the report and the route note say "The nearest project in the plan is about ...".
- PF-02: `city_report._street_named` says both facts where both hold ("mentions this place,
  but not among the projects it proposes. It also lists a project on this street but does
  not say where along it"), used by the report, briefing, route note and deck line; the
  deck's dots say "Mentioned; a project on its street, not where along it", the table
  "Project on its street: ". The route note's street wording is now the report's.
- PF-03: the guide says reports print the sentence and corner pages say nothing.
- New test: `test_a_comment_at_a_place_and_a_project_elsewhere_are_told_apart`, both cases
  on every surface, beside a street named with no comment.
- Checks: `make lint`, `make typecheck`, and `tests/test_plan_items.py`,
  `tests/test_actions.py`, `tests/test_corner_parts.py` pass.

## Verdict, plan-filter-1, round 2

- Tree: 08af9fca4b1028cd065303bcaed67b80e6505365
- PF-01 and PF-02 resolved. The report and route note identify the nearest project. The mixed street case now distinguishes the mention at the intersection from a project with unspecified limits. I also combined the comment, street project and nearby project in both input orders. The full report kept all three facts and both project references.
- PF-03 resolved. The guide distinguishes how reports and corner pages handle a mention without a proposal.
- The reverse diff check and all 260 focused tests passed, including the Chrome briefing print test. I used synthetic plans and did not rebuild real reports. No open findings.
- Verdict: accepted
