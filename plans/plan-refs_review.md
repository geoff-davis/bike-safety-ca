# Review: plan-refs

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `446147f` (PR #284's head, accepted in plan-lines-3); snapshot:
  `/tmp/bsc-review/plan-refs-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `plan-refs-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `../bike-safety-ca-plan-more`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only; started on the user's standing
  yes for report-work loops
- Expires (UTC): `2026-12-11T23:03Z`

## Handoff, round 1

- Tree: `9c39cf0a24790ff6becfca0e91099652c5480516`
- Tier: Standard
- Intended behavior and acceptance criteria: the user asked that the city report
  reference the city's plan for the risky intersections and the route-study findings,
  not only the listed places.
  - `plan_items.findings` also gives the model's corners (`modelled_risk`, by their
    `risk.N` id). Route-study places and barriers get an id from their study, mode,
    words and point (`route_id`), not their position in the list, so the report finds
    them again.
  - A route-study street (a place of kind `street`, or a barrier) is matched only to
    plan items on one of its own streets: a plan item on a street crossing it near the
    study's point is not said to be "in the plan" there. Crossings stay point matches
    like corners. The study gives one point per street, not its line, so this is
    "the point on the street, within 50 m of a plan item on that street", not line
    overlap.
  - The staff report: each place to watch, and each of the model's corners not
    already listed above, gets the same "In the city's plan" / nearest-item line as a
    listed place. Each route-study finding ends with a short note: "(In the city's
    plan: X (cycling), p.N)", at most two items and "and N more", or "(Not named in the
    city's plan)", or the nearest item within the near distance. A crossing found for
    both walking and cycling, given once, gathers the items of both.
  - Plan items with the same place and use are said once (a plan can describe one
    project in a table and again on its own page).
  - The summary count is split by section: listed places, places to watch, the
    model's corners not listed above, route-study findings.
  - Same confirmation and page-link rules as #284.
- Changed areas: `src/bike_safety_ca/plan_items.py` (findings, route_id, match),
  `src/bike_safety_ca/site/city_report.py` (`_watch`, `_risk`, `_findings`, `_merged`,
  `plan_summary`, `_plan_note`, `_plan_page`, `_distinct`). The residents' report shares
  `_watch` and `_findings`.
- Verification: `make check` | staged tree above | 1783 passed | slow tests skipped |
  bsc-implementer-4. Built the three cities' staff reports from real data (outside the
  snapshot); every section gets plan lines and the split count.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | model corner matched | test_the_models_corners_and_the_route_studies_streets_are_matched_too | caught | |
  | street not matched across | same | caught | |
  | route id stable under reorder | same | caught | |
  | note: item / none / nearest; dedupe | test_route_findings_and_every_section_are_set_against_the_plan | caught | |
  | split summary, listed model corner not counted | same | caught | |
  | finding without a point | test_city_summary (existing) | caught | route_id tolerates it |

- Settled decisions (do not re-report): plan named once in the summary, pages only in
  route notes; real line overlap waits for street geometry in the facts.
- Known limitations and out of scope: route-study streets are matched at the study's
  one point.

## Verdict, plan-refs-1, round 1

- PRF-01 (confirmed, blocking), `src/bike_safety_ca/plan_items.py:453` and `:653`. A route-study priority crossing and a treatment barrier with the same study, mode, intersection label and point share a route ID. In the synthetic report, the crossing at Main Street and Oak Street correctly matches a Pine Street project 11 m away under the crossing rule. The barrier matcher correctly excludes it under the street rule. Grouping the matches by the shared ID puts the Pine Street reference on both rendered rows and makes the count say “2 of 2 route-study findings” when only one matches. Keep the identity of each finding kind distinct through matching and rendering.
- PRF-02 (confirmed, blocking), `src/bike_safety_ca/plan_items.py:372` and `:518`. A route-study street labeled “Main Street near Oak Street” loses the Main Street plan item at its exact point. The matcher uses the entire label as a street key and the rendered note says “Not named in the city's plan.” The same synthetic finding labeled “Main Street: Oak Street to Elm Road” includes the item. Use the route facts' street-and-span parsing for these labels before applying the street filter.
- PRF-03 (confirmed, blocking), `src/bike_safety_ca/site/city_report.py:785`. A cycling project described as “Maple Avenue, Oak Street to Elm Road” on p.2 and “Maple Avenue, Elm Road to Oak Street” on p.7 consumes both slots in a route note. Both items match the very same segment and use. Deduplicate by the project location and use so the order of the segment endpoints does not affect the result.

Verification on the supplied snapshot passed 384 targeted tests and the reverse staged-diff check. The three findings were reproduced by running the matcher and renderer with synthetic inputs.

- Verdict: changes required

## Handoff, plan-refs-1 round 2

- Base commit: `8ac76a6` (main with #284 merged; the same tree as `446147f`);
  snapshot: `/tmp/bsc-review/plan-refs-r2/`
- Tree: `1ee8677955ddc9e258d13054ef1e3efd1b887c7f`
- PRF-01: `route_id` starts with the finding's kind (place or barrier), so a crossing
  and a street at one point with the same words keep their own matches.
  Test: `test_a_route_crossing_and_a_route_street_at_one_point_are_told_apart`.
- PRF-02: `_streets_in` keeps the street before "near", "between" or "from", so
  "Main Street near Oak Street" names Main Street.
  Test: `test_a_route_street_near_a_cross_street_is_that_street`.
- PRF-03: `_distinct` keys an item by its street, its two ends in either order and
  its use. Test: added to
  `test_route_findings_and_every_section_are_set_against_the_plan`.
- Checks: `make lint`, `make typecheck`, `tests/test_plan_items.py`,
  `tests/test_actions.py`, `tests/test_site.py`, `tests/test_city_summary.py`
  (249 passed).

## Verdict, plan-refs-1, round 2

- PRF-01 and PRF-02 are resolved. The original crossing and barrier render separate plan notes and count as 1 of 2. The original Main Street near Oak Street finding now shows its plan item.
- PRF-03 (confirmed, still blocking), `src/bike_safety_ca/site/city_report.py:785`. The note now shows the original reversed-ends example once. It still uses both slots when a plan table describes “Maple Avenue, Oak Street to Elm Road” and another page describes “Maple Ave., Elm Rd. to Oak St.” Both cycling items resolve to the same endpoints and match the finding at 0 m. Compare street names and endpoints in a form that recognizes standard street-type abbreviations, while keeping distinct street types apart.
- PRF-04 (confirmed, blocking), `src/bike_safety_ca/plan_items.py:524`. The route export reader accepts a ranked bike-lane barrier with a valid line and no label, and produces a finding with an empty street set. The same-street filter skips its check when that set is empty. In the synthetic export, the barrier follows a north-south line a few metres from east-west Maple Avenue and the rendered note names Maple Avenue's cycling project as part of the barrier. Require evidence of a shared street before naming a plan project for a street finding.

Verification on the supplied snapshot passed 393 targeted tests and the reverse staged-diff check. I reran the three original synthetic reports and reproduced the two remaining cases through the matcher and renderer.

- Verdict: changes required

## Handoff, plan-refs-1 round 3

- Base commit: `8ac76a6`; snapshot: `/tmp/bsc-review/plan-refs-r3/`
- Tree: `941eeccb70f6061aaf170bb37de9e71ccf4c6247`
- PRF-03: `_distinct` compares the street and both ends by `_name_key`: lower case,
  stops dropped, standard abbreviations read in full (Ave. → avenue, Rd. → road, N →
  north ...), the street type kept, so "Maple Ave., Elm Rd. to Oak St." is "Maple
  Avenue, Oak Street to Elm Road" and "Oak Ct." stays apart from "Oak Street". Test:
  added to `test_route_findings_and_every_section_are_set_against_the_plan`.
- PRF-04: a street finding is given a plan item only when the item's street is one of
  the finding's streets; a finding naming no street gets none. Test:
  `test_a_route_street_naming_no_street_is_given_no_plan_item`.
- Checks: `make lint`, `make typecheck`, the four test files above (250 passed).
- Round 3 of 3.

## Verdict, plan-refs-1, round 3

- PRF-01 through PRF-04 are resolved in their original reproductions. The crossing and barrier have separate notes, “near” labels match the named street, reversed endpoints and standard street-type abbreviations combine, and the unlabeled barrier has no plan match.
- PRF-05 (confirmed, blocking), `src/bike_safety_ca/plan_items.py:379` and `:525`. A route finding for “Oak Street near Elm Road” shows an Oak Court cycling project at Pine Road 11 m away. The project is placed correctly at Oak Court, but the street filter strips the type from both names and equates them as “OAK.” Keep explicit street types in the identity used for this filter so the note requires the same street as claimed.
- PRF-06 (confirmed, blocking), `src/bike_safety_ca/site/city_report.py:794` and `:825`. Expanding compass letters in every position merges an N Street project at Oak Avenue on p.5 with a North Street project at Oak Avenue on p.8. The synthetic ranking names two junctions 22 m apart and the matcher returns both projects, but the rendered note drops p.8. Preserve standalone letter street names when normalizing directions, or distinguish the matched project locations before deduplicating.

Verification on the supplied snapshot passed 394 targeted tests and the reverse staged-diff check. I reproduced both remaining cases with the matcher and renderer. Round 3 ends this loop with PRF-05 and PRF-06 open.

- Verdict: changes required

## Loop 2

Loop ID `plan-refs-2`: at most 3 rounds, expires 23:18Z on 2026-12-11. Started on the
user's standing yes for report-work loops; loop 1's findings went 3, 2, 2, each
narrower.

## Handoff, plan-refs-2 round 1

- Implementer: `bsc-implementer-4` (pane `wF:p9`); reviewer `bsc-reviewer`
- Base commit: `8ac76a6`; snapshot: `/tmp/bsc-review/plan-refs-2-r1/`
- Tree: `8fd651f884ea62c94f3ab65f0cbb08f3c0e1af82`
- PRF-05: a route street takes a plan item only when the item's street has its name
  and, where both give a street type, the same type (`plan_items._same_street`,
  `street_type`); the finding keeps its street names (`names`) for this.
- PRF-06: `name_key` (now in `plan_items`, shared with the report) reads street-type
  abbreviations in full but leaves compass letters as they are.
- New, asked by the user: every plan reference in every section (listed places, places
  to watch, the model's corners, route-study notes; nearest-item lines too) is said
  by one formatter, `city_report._plan_said`: where, in the plan's words; its use;
  its priority or "no priority given"; and "<plan name>, p.N" as one link, to
  `#page=N` where page links are allowed. "Not named" names the plan too.
  Test: the shared form is asserted in
  `test_route_findings_and_every_section_are_set_against_the_plan` for a place to
  watch and a route note; PRF-05/06 in
  `test_a_route_street_is_not_another_street_type_of_the_same_name`.
- Not changed: the residents' "Point to the city's own plan" step still lists places
  by page (it names places, not items).
- Checks: `make check` passed (1787 tests).

## Verdict, plan-refs-2, round 1

- PRF-05 (confirmed, still blocking), `src/bike_safety_ca/plan_items.py:402` and `:592`. The original Oak Street versus Oak Court case passes for placed items. The same Oak Street finding still cites a project named “Oak Ct N at Pine Road” because the type check reads only the last word and assumes the plan omitted the type. An unplaced “Oak Court, Pine Road to City limit” also still reaches the Oak Street note with a matching confirmation, because that branch uses the type-stripped street key. Apply the same explicit street-type check to placed and unplaced candidates, including names with a trailing direction.
- PRF-06 is resolved. The N Street and North Street projects both appear in the report with their respective page links.
- PRF-07 (confirmed, blocking), `src/bike_safety_ca/site/city_report.py:800`. The shared formatter changes an eligible, confirmed segment with just a named starting end into a spot. “Oak Street” with a start at Elm Road and an unspecified end renders as “Oak Street at Elm Road.” With the end named and the start unspecified, the same segment renders as “Oak Street,  to Elm Road.” Base the wording on the item kind and say which limit the plan names when one is unspecified.

Verification on the supplied snapshot passed 395 targeted tests and the reverse staged-diff check. Synthetic report checks covered the listed, watch, risk and route references, nearest-item wording, plan-name escaping, and page links on both PDF and landing-page URLs.

- Verdict: changes required

## Handoff, plan-refs-2 round 2

- Implementer: `bsc-implementer-4` (pane `wF:p9`); reviewer `bsc-reviewer`
- Base commit: `8ac76a6`; snapshot: `/tmp/bsc-review/plan-refs-2-r2/`
- Tree: `f7bdb3634d13e5d7d49727d297638170236f08b8`
- PRF-05: `street_type` passes over trailing direction words ("Oak Ct N" is a court),
  and the unplaced items listed for a human look on a route street pass the same
  `_same_street` check as placed ones.
- PRF-07: `city_report._plan_item` words an item by its kind: a segment with one end
  unnamed reads "Oak Street, from Elm Road (other end not given)" or "..., to Elm
  Road (other end not given)"; only a spot reads "at".
- Checks: `make lint`, `make typecheck`, and tests/test_plan_items.py,
  tests/test_actions.py and the site tests (254 passed). New tests:
  test_a_street_type_before_a_direction_still_counts,
  test_an_unplaced_item_on_another_street_type_is_not_a_route_streets_look,
  test_a_plan_item_is_worded_by_its_kind.
- Limits: 3 rounds, 60 minutes from this send.

## Verdict, plan-refs-2, round 2

- PRF-05 and PRF-07 are resolved. An Oak Street note excludes the nearby Oak Court project, the “Oak Ct N” variant, and the confirmed unplaced Oak Court project. Confirmed segments with just a named start or just a named end now state which limit is given and retain their linked plan reference.
- PRF-08 (confirmed, blocking), `src/bike_safety_ca/site/city_report.py:785`. A cycling spot on Oak Street at Elm Road (p.5) and a confirmed cycling segment on Oak Street from Elm Road with its other end unspecified (p.9) both reach the same route note through `report_lines`. The deduplicator keys them by the same street, endpoints and use, so it drops the segment and its page link. A spot and a segment that starts at that spot describe different locations. Retain the project kind when identifying duplicates.

Verification on the supplied snapshot passed 398 targeted tests and the reverse staged-diff check. I reran the open cases through matching and rendering, then reproduced PRF-08 with a synthetic ranking, plan and confirmation.

- Verdict: changes required

## Handoff, plan-refs-2 round 3

- Implementer: `bsc-implementer-4` (pane `wF:p9`); reviewer `bsc-reviewer`
- Base commit: `8ac76a6`; snapshot: `/tmp/bsc-review/plan-refs-2-r3/`
- Tree: `b14cecea53eb2785619d4f88cb091d358328f686`
- PRF-08: `city_report._distinct` keys items by kind too, so a spot at Elm Road and
  a stretch from Elm Road are both said; one item described twice still is said once.
- Checks: `make lint`, `make typecheck`, tests/test_plan_items.py,
  tests/test_actions.py and the site tests (255 passed). New test:
  test_a_spot_and_a_stretch_from_it_are_both_said.
- Limits: round 3 of 3; 60 minutes from the round 1 send of this loop.

## Verdict, plan-refs-2, round 3

- PRF-08 is resolved. Through matching, confirmation and rendering, the cycling spot at Elm Road and the confirmed segment from Elm Road both retain their links. An abbreviated duplicate of the spot is shown once. I verified both the route note and the shared place reference.
- No blocking findings remain. Verification on the supplied snapshot passed 399 targeted tests and the reverse staged-diff check.

- Verdict: accepted
