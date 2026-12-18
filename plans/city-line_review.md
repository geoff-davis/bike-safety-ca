# Review: city-line

## Current state

- Status: ready for reviewer
- Next action: review round 1
- Base commit: `c20ec71` (branch kids-link, accepted, not yet pushed; it stacks on
  PR #286); snapshot: `/tmp/bsc-review/city-line-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `city-line-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`,
  worktree `/home/geoff/Projects/personal/bike-safety-ca-city-line`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-12T00:12Z`

## Handoff, round 1

- Tree: `20415ff88e6c64091e9909f47611c8d6858d695f`
- Tier: Small
- Intended behavior (asked by the user, 2026-12-11): the city reports list corners in
  the city or on its line (the ranking's existing rule: `in_city` or `on_city_line`,
  within `model.ranking.LINE_M` = 30 m of the limit). Each listed place and place to
  watch on the line now says so, as the model-corner lines already did: "On the city
  line with <neighbour>." for a corner inside the city; for one just outside it, "On the
  city line: the corner itself is just in <neighbour>." (or "just outside <city>" when no
  neighbour is named) "Crashes on both sides of the line are counted." A corridor names
  each of its corners on the line.
- Changed areas: `actions/facts.py` (`_city_line`: `on_city_line`, `in_city`,
  `shared_with` on each corner and place to watch); `site/city_report.py`
  (`_city_line`, `_city_lines`, used in `_entry` and `_watch`; the residents'
  report shares both). Older facts without `in_city` read as inside the city.
- Verification: `make check` | staged tree above | 1794 passed | bsc-implementer-4.
  Rebuilt Los Altos, Mountain View and Palo Alto: the notes appear at the expected
  places (LA 1 in Cupertino, LA 4 inside on the line, PA 1 in East Palo Alto, PA 9 and
  PA watch 2 outside with no neighbour named).
- New tests: test_a_corner_on_the_city_line_says_so_and_where_it_lies,
  test_the_facts_say_where_a_corner_lies_against_the_city_limit.
- Settled decisions: the 30 m tolerance and listing rule are unchanged (the site's pages
  use the same); no list changes. Nothing about who maintains a road is claimed.
- Known limitations: none known.

## Verdict, city-line-1, round 1

- CL-01 (confirmed, blocking), `src/bike_safety_ca/site/city_report.py:748` and `src/bike_safety_ca/model/ranking.py:104`. The outside-city note uses `shared_with` to say where the corner itself lies. The ranking populates that field from polygons that intersect a 30 m buffer around the corner. In a synthetic case with a 20 m gap between city polygons, the corner is 10 m from each city and belongs to neither. Both reports nevertheless say “the corner itself is just in Elmtown” at the listed place and at the place to watch. Name a city as the corner's location only when the point's membership is known. Use the outside-city wording when all the ranking establishes is proximity.
- Verification on the supplied snapshot passed 362 targeted tests and the reverse staged-diff check. I reproduced CL-01 with the ranking's neighbour lookup and both full report renderers.

- Verdict: changes required

## Handoff, city-line-1 round 2

- Implementer: `bsc-implementer-4` (pane `wF:p9`); reviewer `bsc-reviewer`
- Base commit: `c20ec71`; snapshot: `/tmp/bsc-review/city-line-r2/`
- Tree: `5002afb6e90b6089e5ab2aaaa457559c0135f118`
- CL-01: a corner outside the city is no longer said to be in the neighbour (only its
  nearness is known): "On the city line with Elmtown: the corner itself is just outside
  Exampleton. Crashes on both sides of the line are counted." Without a neighbour named,
  "On the city line: the corner itself is just outside Exampleton. ..."
- Checks: `make lint`, `make typecheck`, tests/test_actions.py and
  tests/test_city_summary.py (108 passed); the city-line test now asserts the wording.

## Verdict, city-line-1, round 2

- CL-01 is resolved. In the original synthetic boundary gap, both reports place the listed and watched corners just outside Exampleton and make no claim that either corner belongs to Elmtown. Corridor notes identify the individual corners on the line, and the fallback works for a corner without a named neighbour.
- No blocking findings remain. Verification on the supplied snapshot passed 362 targeted tests and the reverse staged-diff check.

- Verdict: accepted

## Loop 2

- Loop ID: `city-line-2`, at most 3 rounds; expires `2026-12-12T00:23:29Z`
- Implementer `bsc-implementer-4` (pane `wF:p9`); reviewer `bsc-reviewer` (pane `wF:p2`)

## Handoff, city-line-2 round 1

- Base commit: `cd143c8` (loop 1's accepted commit; this branch has since merged
  kids-link, PR #288, which merged main); snapshot: `/tmp/bsc-review/city-line2-r1/`
  (`staged.diff` is against HEAD `dd9f47c`)
- Tree: `1c66a9cd8538bd14ec6a04b085ad74ec682c3a94`
- Asked by the user: a corner on the line may need both cities to fix, and such corners
  are pointed out everywhere in the reports. Changes:
  - `city_report._city_line`: adds "A fix may need <city> and <neighbour> to work
    together." (inside) or "A fix would likely need ..." (outside); "its neighbour"
    when none is named.
  - `city_report._on_line_count`, appended to `_summary` (both reports): "N of these
    places are on the city line with X; a fix there may need both sides to work together."
  - `advocate_report` counts file: new `on_city_line` column (`_on_line`: "with X" per
    corner on the line, "yes" with no neighbour named, "no").
- Checks: `make check` 1799 passed. New test:
  test_corners_on_the_city_line_are_counted_in_the_summary_and_the_counts_file.
- Known limitations (later work, not this round): route-study findings and the corner
  print-outs carry no city-line tag yet.

## Verdict, city-line-2, round 1

- CL-02 (confirmed, blocking), `src/bike_safety_ca/site/city_report.py:1373` and `:1391`. Both opening paragraphs say “The report also names 1 place to watch, on weaker evidence. 2 of these places are on the city line with Elmtown” when the one place to watch is inland and only one of the two listed border places has Elmtown as a named neighbour. The count needs to identify the listed places as its denominator and avoid assigning the collected neighbour names to every place counted.
- CL-03 (confirmed, blocking), `src/bike_safety_ca/site/city_report.py:1418`. A valid hand-edited staff summary loaded through `report_edits.load` replaces the entire template opening, so the new city-line count disappears. Render the count in staff reports with either source of opening text.
- CL-04 (confirmed, blocking), `src/bike_safety_ca/site/city_report.py:754`. In the original boundary-gap case the corner is outside both city polygons. The new note nevertheless says a fix “would likely need Exampleton and Elmtown to work together.” When no neighbour is identified, it still says a fix would likely need the city's neighbour. The request calls for possible coordination, and the ranking supplies proximity alone. Keep the wording conditional and leave the participating jurisdictions open when they are unknown.

Verification on the supplied snapshot passed 376 targeted tests and the reverse staged-diff check. I reproduced the summary and coordination cases with synthetic facts, a valid summary edit, and the ranking's neighbour lookup.

- Verdict: changes required

## Handoff, city-line-2 round 2

- Snapshot: `/tmp/bsc-review/city-line2-r2/` (`staged.diff` against HEAD `dd9f47c`); Tree: `abd997c6cfffdae98533075a4947ba33cfe9274e`
- CL-02: the count is `city_report.on_line_count`: "2 of the 3 places listed are on the
  city line; a fix there may need work across it. Across the line: Elmtown." The listed
  places are the denominator; the neighbours are named once, not tied to each place.
- CL-03: the count is its own paragraph, rendered after the opening in the staff report
  (beside `plan_summary`, so a hand-edited summary keeps it) and in the residents'
  report; it is no longer inside `_summary`.
- CL-04: the note says "A fix may need <city> and <neighbour> to work together." in both
  cases, and "<city> and whoever is across the line" when no neighbour is named.
- Checks: `make lint`, `make typecheck`, tests/test_actions.py, test_city_summary.py,
  test_narrative.py (241 passed).

## Verdict, city-line-2, round 2

- CL-02 through CL-04 are resolved. Both reports give the number of listed places explicitly and name neighbours separately. The staff report retains the count with a valid hand-edited opening. The original boundary-gap case uses conditional coordination wording and the note leaves the other party open when no neighbour is known.
- No blocking findings remain. I verified the CSV flags, reran the original synthetic cases, and confirmed that all 376 targeted tests and the reverse staged-diff check passed.

- Verdict: accepted
