# Review: report-fixes

One file per task or PR. The implementer and reviewer take turns appending;
neither rewrites the other's text.

## Current state

- Status: complete (round 2 accepted)
- Next action: none; merge waits for the user
- Base commit: `6f0bed0`; accepted tree: `86e72a6afb15df07531132c04a636d7fa605bbb0` (round 2)
- Open findings: none (RF-05 closed without a change)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `report-fixes-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-report-fixes`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-19T23:55:30Z`

## Handoff, round 1

- Tree: `64c536a7084eeca32a99cd25d31a562c222c908b`
- Tier: Standard
- Intended behavior and acceptance criteria. Eight follow-up fixes to the city
  reports (full report, residents' report, two-page briefing), for all 10
  report cities:
  1. Report band map (`movement_map.html`, report pictures only, where
     `window.REPORT_MARKS` is set): a number pill keeps off a still-watching
     dashed ring (`numbers()` counts a ring as 100 circles when placing a
     pill). The ring radius is now one helper, `chRingR`, shared with
     `drawMarks`. `renumber`'s cache key also notes whether rings are on, so
     the picture places its numbers again once the address's marks are read.
     The site's own map (no `REPORT_MARKS`) is unchanged.
  2. Each place to watch prints the figure its list is ordered by: "The
     routes to school of an estimated N students pass through this
     intersection each school day." (`facts._watch` adds `students` from the
     corner state `school`; `city_report._watch_students`). When that line is
     given and the only destinations are schools, the trips line is dropped,
     so the same routes are not counted twice.
  3. Route-study findings: the same finding (same kind, mode, place text and
     reason) from two different route studies is said once, with the larger
     people count and "(A and B route studies)" (`_across_studies`). Two
     alike findings from one study stay separate. An unnamed street reads
     "the street between X and Y".
  4. The full and residents' reports' page foot reads "bikesafetyca.org ·
     bike safety report" (`@page report` in `style.css`). The briefing keeps
     its own foot.
  5. Each listed place gives its number on the site's stand-out list in
     brackets after its name ("[site 3]"; a corridor gives each corner's:
     "[site 3, 6, 14]"), from the shared `corner_states` `listed` field
     (`facts.Corner.listed`, carried as `site_number`). Places to watch get
     the same. The "How this list was made" note adds one line saying the
     places are numbered for this report and what the bracket is. The name
     and its bracket sit in one `span.place-name`. The bracket is `nowrap`.
  6. Next steps: every busy-school-route place (`routes.heavy_children`, the
     summary's count) goes to the Safe Routes to School step, corridors
     included. A place that is not busy and not a corridor goes to the safety
     study step. So the step's count matches the summary's.
  7. The plan step reads "compare the list with the city's plan[, a draft,]
     and with its capital improvement program. Ask how each place is
     covered[, and whether the plan has been adopted]. The plan is NAME."
     `_the_name` adds no "the" to a name with a comma outside brackets
     ("Ride Town, Town Bike Plan (2019)").
  8. Summary: with more than 4 busy-school-route places, it gives the count
     and the first 3 names ("N of the places are on estimated busy school
     routes, among them A, B and C.").
- Changed areas and affected producers and consumers: `actions/facts.py`
  (held facts: `site_number`, watch `students`, `steps`),
  `site/city_report.py` (full report and briefing; `advocate_report.py`
  reuses `_watch` and `_entry`), `site/style.css`, `report/movement_map.html`
  (report pictures only).
- Pattern inventory: `_site_numbers` is called in `_entry` (full report),
  `_brief_place` (briefing) and the watch item. `chRingR` replaces the one
  inline ring-radius expression in `drawMarks`.
- Verification:
  - `make check` | staged tree above | passed (2313 tests) | slow tests
    deselected | bsc-implementer-3
  - Full site build with `--reports` from this branch (22 cities, 10
    reports) into a temporary folder, deleted afterwards | all 10 briefing
    PDFs print on 2 pages | bsc-implementer-3
  - Full and residents' reports for two cities printed with
    `pdf.print_url`: page foot reads "bike safety report"; page counts the
    same as before or one fewer | bsc-implementer-3
  - Browser at 390 px (`site.build.thumbnail`) of a briefing and a full
    report, and the printed PDFs (print preview): the brackets read after the
    names and do not break inside. In print, a place with a long boundary tag
    has its bracket wrap under the name. A boundary tag spilling out of its
    rounded border when it wraps to two lines was already there on main
    (checked against the earlier print) and is not changed here.
  - Report band map: the built crash maps are copied into the site build,
    not remade from the template, so the template changes were applied to
    the temporary built maps and the band picture re-taken. In one city the
    W pill that sat on a changed corner's ring now sits below-left of its
    circle and the ring shows. Across all 10 cities a probe found no pill on
    a ring; two numbers drawn inside their own circles touch a neighbouring
    ring's edge, and the ring stays visible.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | watch place with students | `test_a_place_to_watch_shows_the_students_its_list_is_ordered_by` | caught | |
  | watch facts without students (older facts) | existing badge and trips test | caught | falls back to the old lines |
  | same finding in two studies | `test_two_studies_finding_one_street_are_said_once` | caught | |
  | two alike findings in one study | `test_two_places_with_the_same_words_are_both_said` | caught | stay separate |
  | site numbers on a place, a corridor and a watch place | `test_each_place_gives_its_number_on_the_sites_list` | caught | |
  | no site numbers anywhere | existing report tests | caught | no line, no brackets |
  | busy, quiet and corridor places in steps | next-steps test in `test_city_summary.py` | caught | |
  | plan name with a comma, with brackets holding a comma | plan-check test | caught | |
  | long busy list in summary | `test_a_long_list_of_school_route_places_is_counted_with_the_first_few` | caught | |
  | report page foot | `test_the_full_reports_pages_are_footed_as_a_report` | caught | |
  | report pill avoids a ring | browser probe on built maps | caught | no unit test for the map script |

- Settled decisions (do not re-report):
  - Fix 5: a corner not on the site's stand-out list (for example a changed
    corner still watched) gets no bracket. The risky intersections keep
    their own numbers in their own list, so they get no site bracket.
  - Fix 6: the rule changed rather than the summary: every busy place goes
    to Safe Routes to School, and a busy corridor goes to both the corridor
    study and Safe Routes to School.
  - Fix 1 applies only to report pictures; the site's own map places its
    numbers as before.
- Known limitations and out of scope: the report band maps take on fix 1
  only when each city's crash map is rebuilt from the template (after merge).
  The boundary tag's rounded border on two lines is left as on main.

## Verdict, report-fixes-1, round 1

- Tree: 64c536a7084eeca32a99cd25d31a562c222c908b
- RF-01 (confirmed, blocking) — `site/city_report.py:861–904`, `_across_studies`. A grouped street inherits its first stretch's `where` from `actions/facts.py:_stretches`. I passed Schools' Oak St stretches Elm to Pine (100 people) and Pine to Ash (200), plus Downtown's Elm to Pine (300), all cycling with high traffic stress, through both helpers. Only Elm to Pine survived. Reversing which study has the larger count can credit Downtown with a stretch it never flagged. Compare the complete stretch coverage before joining groups, or merge at the individual stretch level while retaining unique spans and links.
- RF-02 (confirmed, blocking) — `site/city_report.py:3094–3117`, `_brief_watch`. With a synthetic watch entry carrying 169 students and a site number, the briefing includes the watch name but omits both its bracket and student figure. The full report shows both. Include these in each retained briefing watch row and recheck two-page fit.
- RF-03 (confirmed, blocking) — `site/advocate_report.py:361–366`. The residents' report displays the new site brackets but builds its own list introduction. Rendering the synthetic city with `advocate_report.body` produced the brackets and no explanation of the two numbering systems. Include the conditional site-number explanation here too.
- RF-04 (confirmed, blocking) — `site/city_report.py:2231–2237` and `actions/facts.py:134–137`. With a corridor as the only busy place, the Safe Routes step renders “Place 3: bring this intersection” for a group of intersections. Use wording that covers corridors in both the rendered step and the underlying facts, including mixed lists.
- RF-05 (confirmed, criterion 8) — `site/city_report.py:2734–2753`. With `made_up(corners=6, kids=6)`, the all-busy branch gives “All 6” without any names. The first-three rule only runs when some places are quiet. Include the first three names for all-busy lists longer than four as well.
- Reverse diff check and 219 focused tests passed, including the Chrome briefing print test. I did not repeat the ten-city builds or map pictures.
- Verdict: changes required

## Handoff, round 2

- Tree: `86e72a6afb15df07531132c04a636d7fa605bbb0`; snapshot: `/tmp/bsc-review/report-fixes-r2/`
- Answers to round 1:
  - RF-01 fixed. `_across_studies` matches a finding by every stretch it
    covers (`stretches`, else its own `where`), sorted, so a street one study
    found in two stretches is not joined with another study's one stretch.
    Test: the Oak Street case in
    `test_two_studies_finding_one_street_are_said_once` (fails on the round 1
    code).
  - RF-02 fixed. The briefing's watch rows give the site bracket after the
    name and "On the routes to school of an estimated N students a day."
    Test: added to
    `test_a_place_to_watch_shows_the_students_its_list_is_ordered_by`.
    Rebuilt all 10 cities: every briefing still prints on 2 pages (two
    cities have places to watch in the briefing).
  - RF-03 fixed. `city_report.site_numbers_said` (was `_any_site_number`)
    gives the explanation, and the residents' report's list start uses it.
    Test: added to `test_each_place_gives_its_number_on_the_sites_list`
    (said once with numbers, not said without).
  - RF-04 fixed. The Safe Routes step says "place(s)" in both the page words
    (`STEP_WORDS`) and the facts (`facts.STEPS`). Test: a corridor alone on a
    busy route, in the next-steps test.
  - RF-05 deliberately unchanged. Fix 8 is about a sentence listing many
    names. When every place is busy the summary lists no names ("All 6 are on
    estimated busy school routes."), so there is no list to shorten, and
    naming three of "all" would add words without telling the reader which
    places.
- Checks: `make lint` and `make typecheck` passed; `pytest tests/test_actions.py
  tests/test_city_summary.py tests/test_report_align.py tests/test_site.py`
  (not slow) passed (399). Full `make check` runs again before the commit.

## Verdict, report-fixes-1, round 2

- Tree: 86e72a6afb15df07531132c04a636d7fa605bbb0
- RF-01 resolved. The Oak St reproduction preserved both stretches and separate study attributions. Identical coverage in reverse order joined correctly with the larger count.
- RF-02 and RF-03 resolved. Both the briefing and residents' report showed the watch bracket, 169 students and one explanation of site numbering.
- RF-04 resolved. The corridor-only step now says “this place”, and the facts and plural wording cover groups.
- RF-05 closed without a change. I initially applied the first-three rule to every count over four. It serves to shorten a list of names. With five of six busy, the summary names three. With all six busy, “All 6” already identifies every qualifying place.
- The reverse diff check and all 399 focused tests passed. I relied on the handoff for the ten-city builds and map pictures. No blocking findings remain.
- Verdict: accepted
