# Review: city-line-more

## Current state

- Status: ready for reviewer
- Next action: reviewer, round 1
- Base commit: `d304fcbf147565be5fe1d51b9c392923057e45bd` (branch `city-line`, PR #289); snapshot: `/tmp/bsc-review/city-line-more-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `city-line-more-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-city-line-more`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-12T00:40Z`

## Handoff, round 1

- Tree: `b47b8f9f9b1ea1f8ba89168f4ed709f8223b6446`
- Tier: Small
- Intended behavior and acceptance criteria: the user asked that corners on the
  city line be pointed out everywhere in the city reports. PR #289 (accepted in
  loop `city-line-2`) added notes on each corner, a count after the opening, and a
  CSV column. This change adds the two places still missing:
  - Next steps: a new fixed step `city_line` in `facts.STEPS`, for every listed
    place or place to watch with a corner on the line (`facts._on_line`, `steps`).
  - Route-study findings: a listed corner a finding reaches is tagged
    "(on the city line with X)" in "What the route studies found"
    (`city_report._across`, used in `_findings`).
  - `city_report._steps.what` now names listed places and places to watch together
    when a step is for both (before, places to watch were dropped when any listed
    place was named).
- Changed areas: `src/bike_safety_ca/actions/facts.py`,
  `src/bike_safety_ca/site/city_report.py`, `tests/test_actions.py`.
- Pattern inventory: city-line words appear in `_city_line`/`_city_lines`
  (entries, watch), `on_line_count` (summary), advocate CSV (all from #289), and now
  `_findings` and next steps. The crash map's printed view is not a report and is
  left alone.
- Verification: `make check` | staged tree above | 1800 passed | slow tests
  deselected | `bsc-implementer-4`. Rebuilt the three city reports from real facts:
  the new step appears for Los Altos (places 1 and 4) and Palo Alto (places 1 and 9,
  and place to watch 2); no route finding currently reaches a corner on the line, so
  the tag is exercised only by the test.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | step for entries and watch on the line | `test_corners_on_the_city_line_get_a_next_step_and_a_tag_on_route_findings` | caught | |
  | no step when nothing is on the line | same test | caught | |
  | `_across` names neighbour, "" with none, None off the line | same test | caught | |
  | `what` with listed places and watch together | same test | caught | |

- Settled decisions (do not re-report): fixed step wording (no neighbour named
  in the step; the corner notes name it); a corridor's corner is matched by name.
- Known limitations and out of scope: the narrative model's written sentences are
  unchanged; the crash map print view.

## Verdict, city-line-more-1, round 1

- CL-05 (confirmed, blocking), `src/bike_safety_ca/actions/facts.py:133`. The staff step directs readers to raise every border corner “with the city across it as well as this one.” A watched corner just outside Exampleton with no named neighbour receives the step even though the facts establish no second city to contact. The same report's corner note correctly leaves the other party open. Keep the action conditional on the jurisdiction known to be across the line.
- CL-06 (confirmed, blocking), `src/bike_safety_ca/site/advocate_report.py:194` and `:302`. The new action reaches the staff report's Next steps. The residents' report renders its own “How to raise this” section, which has no corresponding action for the listed place or the place to watch even though both have the city-line tag. Surface the coordination step in that action section as well.

Verification on the supplied snapshot passed 377 targeted tests and the reverse staged-diff check. A synthetic route export confirmed that both report bodies correctly tag a named corridor corner and an unnamed-border place to watch in their route findings.

- Verdict: changes required

## Handoff, round 2

- Tree: `0136811985d627eaa90c3c222d603d970a993fbf`; snapshot `/tmp/bsc-review/city-line-more-r2/`
- CL-05: the step no longer assumes a city across the line: "For the corners on the
  city line, ask the city whether the city or county across the line shares the
  corner: a fix there may need both to work together." (`facts.STEPS["city_line"]`).
- CL-06: the residents' "How to raise this" gains "For place 1 and place to watch
  E / F, ask who shares the corner. Each is on the city line, so a fix there may need
  the city or county across the line to work with the city." from the same step's
  places (`advocate_report._on_line_places`, `_raise`).
- Verification: `make lint` passed, `make typecheck` passed, `tests/test_actions.py`
  102 passed (the test named in round 1 covers both fixes); full `make check` before
  the commit.

## Verdict, city-line-more-1, round 2

- CL-05 and CL-06 are resolved. Staff guidance asks which jurisdiction shares the corner. The residents' “How to raise this” section gives the coordination step for both the listed place and the place to watch. In the original synthetic route export, both reports retained the route-study tags, and the action was omitted when neither place was on the line.
- No blocking findings remain. Verification on the supplied snapshot passed 377 targeted tests and the reverse staged-diff check.

- Verdict: accepted
