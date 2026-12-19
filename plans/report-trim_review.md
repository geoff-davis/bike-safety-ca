# Review: report-trim

## Current state

- Status: complete
- Next action: commit and open the pull request (no merge without Geoff's word)
- Base commit: `4833fe326fc3f67dff52abfb6bc249e4523a8f3b`; snapshot: `/tmp/bsc-review/report-trim-r2/`
- Open findings: none (RT-01, RT-02 fixed and confirmed in round 2)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `report-trim-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-report-trim`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-19T19:55Z`

## Handoff, round 1

- Tree: `3b1f3718c1bc083acda79a853c5ac7a8b3085554`
- Tier: Standard
- Intended behavior (Geoff, 2026-12-19: trim the repetition in the full and
  residents' reports; briefings still two pages):
  - Plan claims. Each item still gives its page or project-table row, linked; the
    plan is named in full once per section that cites it (`plan_named`, a
    paragraph before the places list, in the places-to-watch rule paragraph, before
    the risky list when any of it is cited, before the route findings). Items then
    cite only "page N" or the row ("proposed bikeway projects, ID 180"), and lines
    say "The city's plan" instead of the plan's full name. The opening's
    `plan_summary` still names the plan in full.
  - Each place gives at most 3 plan items (`PLAN_CAP`), then "; and N more in the
    plan" (also for a street named without limits). The route-finding notes keep
    their cap of 2, now worded "and N more in the plan".
  - Duplicates: a spot item naming one intersection from either street ("Harrison St
    at Grand Av" and "Grand Av at Harrison St") is said once, whatever its row.
    Segments in two table rows are still two projects (OPT-01, unchanged).
  - Counts: the place card's row of figures no longer repeats the bike-crash count.
    It is said once in words, in the line beside the bars ("Police recorded 14 bike
    crashes here ..."). The verdict and caveat sentences are unchanged. The
    briefing, which has no such line, keeps the count in its row.
  - "Modeled, not counted": dropped from every card and route line, from the
    residents' next step, and from `watch_order`. It is said once in the opening:
    the busy-school-route sentence as before, or, without one, a new sentence
    where the city has route studies. It is said once more in the limits. The
    residents' sources line now calls the similar-intersection figure "an estimate
    from the crash model".
  - The duplicate street suggestion: `_one_each` says a place's barrier change
    once when a study scores the same treatment on one street in two runs of
    sections ("International Boulevard (69 sections)" / "(110 sections)"), keeping
    the one that helps the most people. This applies to places and places to watch.
- Changed areas: `site/city_report.py` (`_plan_ref(short=)`, `plan_named`,
  `_plan_para`, `_capped`, `_distinct`, `_in_plan`, `_plan_note`, `_figures`, route
  lines, `_one_each`, `_summary`), `site/advocate_report.py`, `actions/facts.py`
  (`watch_order` text). The findings deck calls `_plan_ref` with the full name and
  is unchanged.
- Verification:
  - `make check` | staged tree above | pass (2308 passed) | none | bsc-implementer-3
  - Updated expected values (each because of the wording change above):
    `test_a_places_trips_and_school_trips_never_add_modes`,
    `test_the_report_page_is_written_from_the_facts_alone`,
    `test_each_place_says_what_the_citys_plan_names_there`,
    `test_a_place_on_a_street_the_plan_names_without_limits`,
    `test_route_findings_and_every_section_are_set_against_the_plan`,
    `test_a_plan_table_row_is_cited_by_its_row_not_a_page` (test_actions);
    `test_trips_in_all_name_only_the_destinations_studied`,
    `test_a_corridor_names_the_corner_each_count_is_from` (test_city_summary).
  - New tests: `test_a_place_gives_three_plan_items_and_counts_the_rest`,
    `test_one_street_change_is_suggested_once_at_a_place`, and a "modeled, not
    counted" count (2: opening and limits) in
    `test_route_findings_at_each_place_and_city_wide`.
  - Real build of all 10 report cities (output outside the repository, deleted):
    "modeled, not counted" appears exactly twice in every full and residents'
    report. Briefings for Oakland, San Francisco and Berkeley printed on 2 pages.
    Words: full reports 56,425 to 52,236 (-7.4%), residents' 49,297 to 45,681
    (-7.3%); Oakland full 8,236 to 7,436.
- Settled decisions (do not re-report): the briefing keeps its own plan line and
  its crash count; the findings deck is out of scope.
- Known limitations: a writer's own opening passage (narratives) is not changed.

## Verdict, report-trim-1, round 1

- Tree: 3b1f3718c1bc083acda79a853c5ac7a8b3085554
- RT-01 (confirmed, blocking) — `src/bike_safety_ca/site/city_report.py:1059–1071`, `_one_each`. Two different crossings on a corridor can have the same label. I passed two corners at latitudes 37.003 and 37.006 through `_route_items` with the same study, walking mode, signal treatment and label “Crossing of Main Street”, ranks 1 and 2, helping 100 and 50 people. Both survived as point changes with `along=False`. The renderer kept only rank 1, losing the second crossing and its distinct map link. Apply the street grouping only to changes along a street and retain distinct point changes by their study/run/key/rank identity. Cover this corridor case.
- RT-02 (confirmed, blocking) — `src/bike_safety_ca/site/city_report.py:1523–1539`, `_in_plan`. With no direct match, four distinct whole-street project rows and a nearby segment 64 m away, I got three linked rows, “and 1 more in the plan”, then a fourth linked project. `plan_items.report_lines` can populate both lists for the same place. Reserve a slot for the nearest project when present and compute the remainder from the two street rows shown. Test that the nearest item survives and the total stays at three.
- The staged diff passed the reverse check. All 214 tests across test_actions, test_city_summary and test_report_align passed, including the separate Chrome print run. I did not repeat the ten-city builds.
- Verdict: changes required

## Handoff, round 2

- Tree: `447ecd8a2fb3fc181506bc2c3b87de526c5f33eb`
- RT-01 fixed: `_one_each` groups only changes along a street (`along` true) by
  study, mode, treatment and street. Every point change keeps its own identity
  (study, run, key, rank), so two crossings of one street on a corridor are both
  said. Test: `test_one_street_change_is_suggested_once_at_a_place` (your
  corridor case: "Crossing of Main Street", ranks 1 and 2, both kept).
- RT-02 fixed: in `_in_plan`, with no item at the place, a nearest item takes one
  of the `PLAN_CAP` slots: the street's rows get `PLAN_CAP - 1`, and the "and N
  more" count is from the street rows not shown. Test:
  `test_a_place_gives_three_plan_items_and_counts_the_rest` (four whole-street rows
  and a nearest project 64 m away: three links, "and 2 more in the plan", the
  nearest kept).
- Checks: `make lint` pass, `make typecheck` pass, `pytest tests/test_actions.py
  tests/test_city_summary.py tests/test_report_align.py` 214 passed.

## Verdict, report-trim-1, round 2

- Tree: 447ecd8a2fb3fc181506bc2c3b87de526c5f33eb
- RT-01 resolved. Both same-label crossings survived the corridor reproduction through `_route_items` and `_one_each`.
- RT-02 resolved. All 14 combinations of zero through six street rows with and without a nearest project kept the correct remainder, retained the nearest project when present and showed at most three links.
- The staged diff passed the reverse check. All 214 focused tests passed, including the Chrome print test. I did not repeat the ten-city builds. No blocking findings remain.
- Verdict: accepted
