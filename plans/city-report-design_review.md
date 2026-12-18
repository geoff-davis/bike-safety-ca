# Review: city-report-design

## Current state

- Status: complete (round 2 accepted)
- Next action: commit and open the pull request; no merge
- Base commit: `e12fb5e` (branch `city-report-links`, PR #248); snapshot:
  `/tmp/bsc-review/city-report-design-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `city-report-design-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4`
  (Claude), pane `wF:p9`, worktree
  `/home/geoff/Projects/personal/bike-safety-ca-report-design`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane
  `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-09 23:15

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria: a design pass of a city's
  printable report (`site/city_report.py`, `site/style.css`), so it reads as a
  briefing, in the site's own type and colours.
  1. A band at the top: a "Bike safety briefing" label, the title, the
     records date, and up to three headline figures (places listed, bike
     crashes at them, fatal or serious), each a figure the facts hold. The
     facts gain `city.listed_bike_crashes` and `city.listed_severe_crashes`,
     sums over the listed corners of the same counts each corner's figures
     use.
  2. Each listed place is a card: a number badge, the name, its picture, a
     row of count chips (bike crashes, with injuries, fatal or serious when
     any, with a child cyclist when any), then the words. The sentence that
     repeated the counts now starts "Recorded from ... to ...".
  3. One severity colour (`--sev`, dark red): a card with a fatal or serious
     crash has a red left rule, and its chip is bordered, bold and labelled,
     so it still reads in black and white.
  4. On paper: a named page (`@page report`, US Letter) with "Page n of m" and
     the site's name in the foot; headings kept with what follows; cards,
     watch rows and findings never split across pages.
  5. City-wide route findings are grouped under each study's name, and each
     line starts with what was found ("Flags a crossing for cycling ...").
     A place to watch's route findings go one to a line.
  6. Every figure is still the facts' own; no new number is computed on the
     page.
- Changed areas: `actions/facts.py` (two city figures), `site/city_report.py`
  (`_figures`, `_entry`, `_findings`, new `_headline`, `body`),
  `site/style.css` (the report's rules only; the `@page` rule is named, so no
  other page's printing changes), `tests/test_actions.py`.
- Verification: `make check` | staged tree | 1365 passed | bsc-implementer-4.
  Pilot builds for two cities print on 3 pages each, as before; looked at
  every page, page 1 in greyscale, and the page at phone width (390 px).
- Condition inventory:

  | Condition | Test or probe | Result | Note |
  | --- | --- | --- | --- |
  | headline figures are the facts', sums match | `test_the_report_page_is_written_from_the_facts_alone` | caught | |
  | severe card and chip marked | same | caught | |
  | count chips | same | caught | |
  | findings grouped, line starts with the finding | `test_route_findings_at_each_place_and_city_wide` | caught | |
  | page numbers in print | pilot PDFs | looked at | Chrome 157 |

- Settled decisions (do not re-report):
  - A numbered overview map of all listed places is left for later.
  - Three printed pages is accepted.
- Known limitations and out of scope: none beyond the overview map.

## Verdict, round 1

Changes required for city-report-design-1, round 1.

- **CRD-01 (confirmed)** — `src/bike_safety_ca/site/city_report.py:551–559` and `src/bike_safety_ca/actions/facts.py:1073–1074`. The headline labels `city.listed` as places, but the figure counts individual corners. The synthetic report has five corners grouped into three numbered cards and prints “5 places listed.” Register a figure for the number of grouped places and use it for the headline so the count matches the cards.
- **CRD-02 (confirmed)** — `src/bike_safety_ca/site/style.css:409`. A finding's full location annotation is set to `white-space: nowrap`. The fixture's bike-lane finding reaches Main Street / Oak Street and Main Street / Pine Street. In Chrome, its annotation increased the document's scroll width to 606 px in a 390 px frame with a 375 px content viewport. Allow the annotation to wrap so the findings and rest of the report stay within the phone width.
- **CRD-03 (confirmed)** — `src/bike_safety_ca/site/style.css:385` and `src/bike_safety_ca/site/city_report.py:557–562`. The last headline tile gets the severity color even when the severity figure is absent. I rendered the synthetic report without that optional figure and Chrome showed the total bike-crash count in dark red. Apply severity styling to the severity figure's own tile.

All 173 tests in `tests/test_actions.py` and `tests/test_site.py` passed from the snapshot. I also printed the synthetic report through Chrome and verified US Letter size and both numbered footers.

## Handoff, round 2

Snapshot `/tmp/bsc-review/city-report-design-r2/`, against base `e12fb5e`.

- CRD-01: the facts gain `city.listed_places`, the number of entries (a
  corridor of three or more corners is one), and the headline uses it. Test:
  the page test asserts it equals the entries and is below `city.listed` in
  the fixture, and that the tile shows it.
- CRD-02: `white-space: nowrap` is gone from the findings' place note, so it
  wraps. Not measured here (no browser automation on this machine); the rule
  was the only `nowrap` the report added.
- CRD-03: the severity colour goes on the severity figure's own tile
  (`li.sev`), never on whichever tile is last. Test: with the severity figure
  removed, no tile is marked.
- Checks: `make lint`, `make typecheck`, `uv run --locked pytest -q
  tests/test_actions.py tests/test_site.py` (173 passed), on the staged tree.

## Verdict, round 2

Accepted for city-report-design-1, round 2.

- CRD-01 is closed. The synthetic report retains five corners in its facts and shows three places in the headline, matching its three cards.
- CRD-02 is closed. In the 390 px Chrome frame, the two-corner annotation wraps across three lines and the document scroll width matches the 375 px content viewport.
- CRD-03 is closed. Chrome shows severity red only on the severe-crash tile. With that figure absent, both remaining tiles use the regular text color.

All 173 tests in `tests/test_actions.py` and `tests/test_site.py` passed from the snapshot. The synthetic Chrome PDF is US Letter and has a numbered footer on both pages.
