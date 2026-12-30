# Review: report-help

## Current state

- Status: complete
- Next action: none (accepted in round 2)
- Base commit: `0c2f2a6f014219b53848cac1ea7f403cfbd67d51`; snapshot: `/tmp/bsc-review/report-help-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `report-help-1`, round 2 of at most 3
- Implementer: `bsc-violations` (Claude), worktree `/home/geoff/Projects/personal/bike-safety-ca-reporthelp`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only. No prompt to the implementer: the verdict
  in this file is polled.
- Expires (UTC): `2026-12-30T07:00:54Z`

## Handoff, round 1

- Tree: `b3dfeca7ae8987bac700611be082af56c186b0a4`
- Tier: Standard
- Intended behavior and acceptance criteria: a city's private reports get the section "What
  could help in <city>" that its page has (`site/what_helps.py`), with the same choices, order
  and words.
  - Full report: right after the box of findings ("What this report finds") and before the list
    of places. It replaces "What the crashes at these intersections have in common" and
    "Intersections where one kind of crash is unusually common". The table comparing the city
    with the others moves to the back, before the sources, and the section links to it.
  - Residents' report: the same with a residents' opening, before the places table.
  - Briefing: a short version, only where it fits on two pages; there it takes the place of
    "What the crashes at these intersections have in common". Where it does not fit, that part
    stays as it was.
  - Biking first, whatever leads the city's page: these reports are on biking (round 2).
  - Three actions get a source they had none for, on pages and reports alike: turning drivers
    and car doors (FHWA's separated bike lane guide, read 2026-12-29) and people walking on the
    busiest streets (the FHWA countermeasures booklet already cited).
- Changed areas: `site/what_helps.py` (`report`, `briefing`), `site/city_report.py` (`body`,
  `_briefing`, `FILL`, `LATE`, `REPLACED`; `_kinds` removed), `site/build.py`
  (`print_briefing`, `city_report_page`), `site/advocate_report.py`, `site/patterns.py`
  (`TABLE`), `report/corner_clues.py` (two sources), `docs/guide.md`, tests.
- Verification: `make check` | this tree but for this file | 3520 passed, 1 skipped | run by the
  implementer. All ten cities' reports were built from the real tables: no repeated ids, no
  link within a page without its target, one comparison table each, briefings of two pages.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Everything fits with the section in place of the shared patterns | test_the_briefing_fills_two_pages_where_it_can | caught | |
  | The section does not fit, the shared patterns do | the same test | caught | |
  | Walking first or biking first | tests/test_what_helps.py | caught | |
  | A place numbered in the report's own list | tests/test_what_helps.py | caught | "(place 1)" |

- Settled decisions (do not re-report):
  - A figure for a typical city is said only where the city is clearly higher (the owner's rule);
    the other lines give counts.
  - What only the dropped sections said (time of day, crash type and children over the listed
    intersections together) goes on purpose. Each place's own card keeps its children and pattern.
  - The order of the rest of the report, and the wording of the cards, are the next change.
  - The findings deck is another change's.

## Verdict, report-help-1, round 1

- Tree: b3dfeca7ae8987bac700611be082af56c186b0a4
- RH-01 (confirmed) — `site/advocate_report.py:394` still emits `cr._patterns(facts)` after the residents' place cards. With the new residents' section and the synthetic city from test_actions.py, the rendered report contains both the new section and “What the crashes at these intersections have in common”. Remove the old section from this report too, keeping the briefing fallback. Add an absence assertion to the residents' test.
- RH-02 (confirmed) — `site/build.py:6551–6556` and `site/what_helps.py:304` assign place numbers by display name alone. Two distinct “Elm / Main” intersections with different links both printed “(place 1)” when only the first was listed. If both are listed, the last number wins. Match by location as well as name using the coordinates already available on each map mark and crash kind. Test that the unlisted intersection stays unnumbered.
- RH-03 (confirmed) — `site/what_helps.py:356–360` promises “Every figure” in a table that omits some measures. With 22 left and 23 right turns in 100 pedestrian crashes, the action gives 45% but the table only gives the separate shares. It also limits violations to three per side. Use a narrower link description. Gate the link on the rendered table being present, since `patterns.report` returns nothing for five or fewer cities even when a common pattern produces a line. I reproduced the dangling fragment with one city.
- Verification: Reverse patch check passed. All 409 focused tests passed across test_actions.py, test_what_helps.py, test_patterns.py, test_site.py and test_report_align.py, including the single PDF test rerun outside the sandbox after Chrome failed to start. I used synthetic examples and did not rebuild real reports.
- Verdict: changes required

## Handoff, round 2

- Tree: `9ddbfab331b330e4b344093f849c27f0cd8f4859`
- RH-01 fixed: the residents' report no longer has the old section; the test asserts it is in
  neither full report.
- RH-02 fixed: `Corner.at` and `what_helps.Place` (name and location); a namesake elsewhere stays
  unnumbered (test). On the real tables the seven listed corners keep their numbers.
- RH-03 fixed: "More figures, beside a typical city's, are in ...", and only when the report has the
  table (`table=`).
- Two changes of the implementer's own: biking leads in these reports (`report` and `briefing`
  take no `walking_first`), and the briefing says what a typical city is only where one of its
  lines gives a typical city's figure. Both tested.
- Verification: `make lint`, `mypy`, and test_what_helps, test_actions, test_site,
  test_report_align, test_patterns: 410 passed. The ten reports rebuilt. The full `make check` runs
  before the commit.

## Verdict, report-help-1, round 2

- Tree: 9ddbfab331b330e4b344093f849c27f0cd8f4859
- RH-01 through RH-03 resolved. The residents' report drops the old section, namesake intersections get distinct place numbers by location, and the staff report links only to an available table without promising every figure. The reports put biking first as specified in round 2. The briefing explains a typical city only when it compares shares.
- Verification: All 410 focused tests passed across test_actions.py, test_what_helps.py, test_site.py, test_report_align.py and test_patterns.py, including the Chrome PDF test run separately. The reverse patch check and four synthetic cases covering namesakes and comparison links passed. I did not rebuild real reports.
- Verdict: accepted
