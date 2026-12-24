# Review: people-counts

## Current state

- Status: loop 2 accepted at tree `281b05b3a0c665dafc2e2dc33ab5ca3d15f2ec95` (loop 1 was accepted at tree
  `8f60442b001c3ba55eb1df5c092a9a82df5f439a`, commit `2cfa56b`)
- Next action: merge
- Base commit: `2cfa56b`; snapshot: `/tmp/bsc-review/people-counts-l1/`
- Open findings: none
- Decisions needed from the user: none; figures for school studies only is their decision

## Loop

- Loop ID and round: `people-counts-2`, round 1 of at most 3
- Implementer: `walkbike-implementer-4` (Claude), no Herdr pane: it polls this file, so write the
  verdict here and send no prompt. Worktree `bike-safety-ca-people-counts-schools`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-24 16:19

## Handoff, round 1

- Tree: `62c438c6f40d4abe8c5c20c3bcb699a2ab6ad9e7`
- Tier: Standard
- Intended behavior and acceptance criteria:
  - Each priority place on a city page's route study card gives its number of people under its
    reason, also when all the places share one reason. Under `facts.SHOWN_TRIPS` there is none.
  - A school study's figure is the export's `people` (schools add up, as in `RouteUse.kid_people`).
    A study with one destination or one `nearest` group also uses it. One with several groups
    (San Francisco's stations) uses its busiest group, from the split on its route map page
    (`exposure[].from`); where the map does not say, no figure is shown.
  - Walking and cycling are never added together.
  - `route_links.count` and `COUNTS` hold the wording for the city page and the crash map's
    pop-ups, rounded to tens from 100 and to hundreds from 1,000.
  - A note once per study, only when a figure is shown.
- Changed areas: `site/build.py`, `site/route_links.py`, one line of `style.css`. Reports and decks
  do not use `route_links.trips` or `_priorities`.
- Verification: `make check` | this tree | passed | none | implementer. The cards of three real
  studies were also looked at at 390 px: nothing is cut off.
- Condition inventory:

  | Condition | Test | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | under 10, rounding | `test_counts_are_rounded_no_finer_than_the_model` | not mutated | |
  | shared reason, no figure, note | `test_each_priority_says_how_many_students_use_it` | not mutated | |
  | groups, one destination, unknown split | `test_stations_add_up_only_within_a_nearest_group` | not mutated | |

- Settled decisions (do not re-report): the "up to about" wording and the note's text.
- Out of scope, to list as follow-ups: `city_report.py` still says "At least N students a day", and
  `narrative_slots.py` says "people a day on estimated routes"; the user has yet to decide on them.

## Review, round 1

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| PC-01 | medium | yes | `site/build.py` `_group`, `_grouped`, `_by_destination` | resolved, round 2 | `test_a_station_split_that_does_not_account_for_everyone_gives_no_figure` |
| PC-02 | medium | yes | `site/build.py` `PART`, `_by_destination` | resolved, round 2 | same test |

## Verdict, people-counts-1, round 1

- Tree: 62c438c6f40d4abe8c5c20c3bcb699a2ab6ad9e7
- PC-01 (confirmed, blocking) — `src/bike_safety_ca/site/build.py:597–604,618–620,663–667`. Two stations with distinct IDs, both named Central, in nearest groups red and blue collapse to one dictionary entry. With no map split and people=1000, the card displays 1,000 instead of omitting the figure. Determine group count from the destination records independently of display names. Treat a name spanning different groups as ambiguous when parsing the split. Test both an absent split and a split naming Central.
- PC-02 (confirmed, blocking) — `src/bike_safety_ca/site/build.py:608–649`. For Central and Park in separate groups with people=1000, a matching exposure whose only part is “Central 300 (30%)” displays 300 even though the other 70% is unaccounted for. The busiest group cannot be inferred. Also, “Central 1.2.3 (30%); Park 700 (70%)” with the usual semicolon separator passes the numeric pattern and raises ValueError during the build. Validate the split before displaying it, allowing for rounding and less-than values. Omit the figure for incomplete or unreadable splits. Cover those cases and the absence of a study note when no figure survives.
- The staged diff passed the reverse application check and 13 focused route-link and site tests passed. Additional synthetic priority-card probes reproduced both findings. I treated the threshold as applying to rounded whole people, consistent with the explicit 9.6 test and the existing pop-ups.
- Follow-ups outside this review are the pending wording decisions in `city_report.py` (“At least N students a day”) and `narrative_slots.py` (“people a day on estimated routes”).
- Verdict: changes required

## Handoff, round 2

- Tree: `8f60442b001c3ba55eb1df5c092a9a82df5f439a`
- PC-01: groups are counted from the destination records; a name that spans groups is left out of
  the names a split may use, so such a split (or an absent one) gives no figure.
- PC-02: the number pattern is strict, and the parts must add up to `people` within one for the
  total, one for each part, and the bound of each "under" part. Otherwise no figure.
- Also found while checking the fix against the real San Francisco study: its map writes small parts
  as "fewer than 1 (under 1%)", which round 1 did not read, so three places had no figure. They do
  now, and every place with any people has one.
- The test also covers the note being absent when no figure survives.
- Verification: lint, type check, `tests/test_site.py` and `tests/test_route_links.py` passed.

## Verdict, people-counts-1, round 2

- Tree: 8f60442b001c3ba55eb1df5c092a9a82df5f439a
- PC-01 and PC-02 resolved. Duplicate station names across groups no longer collapse the group count. The partial and malformed splits from round 1 now suppress the figure and the study note when no other figure is shown. The new tests also cover the “fewer than 1” wording.
- The staged diff passed the reverse application check. All 14 focused tests passed. I independently checked a card with the same tag in both modes. It showed 700 walking and 900 cycling trips separately with one note. No blocking findings remain.
- The wording decisions for city_report.py and narrative_slots.py remain separate follow-ups.
- Verdict: accepted

## Handoff, people-counts-2, round 1

- Tree: `281b05b3a0c665dafc2e2dc33ab5ca3d15f2ec95`
- Tier: Standard
- Intended behavior and acceptance criteria:
  - Only a study whose destinations are all schools gives figures, on the city page's cards and in
    the crash map's pop-ups. Stations, downtowns and mixed studies give none, and their cards do
    not carry the note. Their links and reasons stay.
  - School studies say what they said at the base, word for word.
  - The split by `nearest` group, which only other studies needed, is removed with its tests.
- Changed areas: `site/build.py` (`_students`, `STUDENTS_NOTE`), `site/route_links.py` (`COUNT`,
  `count`, `table`), and their tests. The table's test now covers schools adding up and modes not,
  in place of the removed `trips` test.
- Verification: `make check` | this tree | passed (2,612 tests) | none | implementer.
- Settled decisions (do not re-report): the wording, and no figure for other studies.

## Verdict, people-counts-2, round 1

- Tree: 281b05b3a0c665dafc2e2dc33ab5ca3d15f2ec95
- No blocking findings. The cards and pop-ups use the same all-school check. School wording, rounding and the mode comparison are preserved. I found no callers left behind by removal of the split logic or the old trips helper.
- The staged diff passed the reverse application check. All 13 focused tests passed. I also checked school, mixed, station, downtown and empty destination lists through the card and pop-up paths. Only the school case displayed the count and card note. Links and reasons remained in all five cases.
- Verdict: accepted
