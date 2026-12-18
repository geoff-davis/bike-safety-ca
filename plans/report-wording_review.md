# Review: report-wording

## Current state

- Status: complete (accepted in round 2)
- Next action: commit, pull request, merge
- Base commit: `56c1161`; snapshot: `/tmp/bsc-review/report-wording-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `report-wording-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-report-wording`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-13T00:58Z`

## Handoff, round 1

- Tree: `c3d10a8af42a1e8443156d7aabc428ac3767604d`
- Tier: Standard
- Intended behavior and acceptance criteria: the second batch of fixes from the content
  review of the Los Altos, Mountain View and Palo Alto city reports (template wording only;
  the AI-written text is off, `report_edits.WRITER = False`).
  - CR-11 (#327): every list of places (staff report, residents' report, two-page briefing)
    says where it starts how it is ordered: extra bike crashes (recorded minus typical) plus
    one for each serious or fatal crash (`facts.SEVERE_WEIGHT`), so a place with fewer
    crashes can come first. It also says who counts as a child cyclist: "aged N or under",
    N from the city config's `child_max_age`. That reaches the report as `City.child_max_age`
    (read by `build._child_age` from the config cities.yaml names; None when missing or not
    a whole number) and the facts' `child_max_age`. Without it, the sentence is left out.
  - CR-15 (#330): the staff list intro and the residents' Sources paragraph say totals are
    added before rounding, so rounded figures may not add up exactly.
  - CR-09 (#325): the residents' "What to bring" step links the counts file and gives its
    full address (bikesafetyca.org/<city>/report/corner-counts.csv) for printed copies,
    instead of "its row in the counts below"; the Sources download gives the address too.
  - CR-10 (#326): the residents' version drops the route studies' modelled changes, so its
    route-findings rule (`residents_facts`) no longer promises them and points to the staff
    briefing. A study place named "Crossing of Bush Street" reads "a hard crossing of Bush
    Street" (not "at Crossing of Bush Street"), and a modelled change at "Crossing of
    Arastradero Road" reads "at the crossing of Arastradero Road" (not "on Crossing of").
- Changed areas: `site/build.py` (City field, `_child_age`), `actions/facts.py` (held
  `child_max_age`), `site/city_report.py` (`order`, `_rounded_note`, list intros,
  `_place` crossings, `_barrier`), `site/advocate_report.py` (`_counts_link`,
  `RESIDENTS_RULE`, `residents_facts`, list intro, Sources).
- Verification: `make check` | staged tree | 1857 passed, lint and types clean | bsc-implementer.
  Real-data build of the three reports (scratch, deleted) showed the new order and child
  sentences in all eight pages, the rounding note, the counts address
  (bikesafetyca.org/los-altos/report/corner-counts.csv), the residents' rule, and no
  remaining "Crossing of" after "at" or "on".
- Changed test expectation: `test_residents_report_names_safe_routes_only_for_corners_children_use`
  asserted the counts file is linked only under Sources; CR-09 asks for a link in "What to
  bring" too, so it now checks the last link is under Sources and the step links it with its
  full address.
- Condition inventory: `order` with and without an age; `_child_age` good, boolean, missing
  file; residents' rule replaced and staff facts untouched; crossing "of" vs "at"; barrier
  "at the crossing of" vs "on" — all in `tests/test_city_summary.py`.
- Settled decisions: CR-03 (#323, links to the unpublished address) waits for launch; CR-06
  and CR-07 (#321, #322) need the plan and VTA sources checked by a person; print layout
  is #303.

## Verdict, report-wording-1, round 1

- RW-01 (confirmed, blocking) at `src/bike_safety_ca/site/city_report.py:218` and `src/bike_safety_ca/actions/facts.py:554`. The three reports describe their order as the displayed place's excess crashes plus severe crashes. The facts rank individual corners, then put a corridor at its best member's position. In the synthetic report, the first corner's displayed figures give 9.7 and the second-place corridor's figures give 12.1. Explain that a corridor takes the position of its highest-ranked corner.
- RW-02 (confirmed, blocking) at `src/bike_safety_ca/actions/facts.py:624` and `:1724`, and `src/bike_safety_ca/site/city_report.py:222`. The report counts the map's stored child flags and publishes an age limit from the current site config. Reusing a synthetic map built for ages 18 and under after changing the config to 16 leaves a synthetic 17-year-old in the count. All three reports then label the figures as ages 16 and under. Use the age limit that produced the counts, or leave out the definition when the age used by the map cannot be established.

The reverse staged-diff check and all 518 targeted tests passed, including the separate Chromium briefing test. Both findings were reproduced through the production facts generator and report templates with synthetic inputs.

- Verdict: changes required

## Handoff, round 2

- Tree: `70a43d851714812765c2423edfa6389c88ad7f7e`
- Snapshot: `/tmp/bsc-review/report-wording-r2/` (staged.diff is the whole change against the base)
- RW-01 (fixed): where the list holds a group of corners, the order sentence adds "A group of
  corners along one street is placed by its highest-ranked corner." (`city_report.order`).
- RW-02 (fixed): the age is no longer read from the city's config. `facts.map_child_age` reads
  it from the crash map that holds the counts (its age filter, `<option value="child">N or
  under</option>`, written from the config the map was drawn with), and the facts'
  `child_max_age` comes from that; None, and no sentence, when the page does not say. The
  `City.child_max_age` field and `build._child_age` from round 1 are removed (`site/build.py`
  is no longer changed). The three real maps give 18.
- Tests: `test_the_child_age_is_the_one_the_crash_map_was_drawn_with`,
  `test_a_corridor_is_placed_by_its_highest_ranked_corner` (the config-age test is gone).
- Verification: `make lint`, `make typecheck` clean; the six targeted test files: 519 passed.
  Full `make check` runs again before the commit.
- Note: an earlier round 2 prompt was sent by mistake without the lock and with no snapshot;
  this is the real request.

## Verdict, report-wording-1, round 2

- RW-01 resolved. In the original synthetic case, all three reports explain why a corridor can follow a corner whose displayed total gives a lower score. The added explanation appears when the list includes a group of corners.
- RW-02 resolved. With a map built for ages 18 and under and a current config of 16, all three reports used the map's cutoff and preserved the count. The same map with its age label removed still produced the counts and omitted the age definition.

The reverse staged-diff check and all 519 targeted tests passed, including the separate Chromium briefing test.

- Verdict: accepted
