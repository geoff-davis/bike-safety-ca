# Review: city-report-pages

## Current state

- Status: ready for reviewer
- Next action: review round 1
- Base commit: `71e798e` (branch city-report-facts, PR #241, not merged); snapshot: `/tmp/bsc-review/city-report-pages-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `city-report-pages-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-city-report-pages`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-09T20:11:44Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria:
  - `src/bike_safety_ca/site/city_report.py`: a city's printable report body built
    only from the facts dict (`actions.facts.facts`). Every number is a figure the
    facts hold, printed in its `text`. A missing figure raises KeyError rather than
    printing anything. Sections:
    - header (records-through, build date, links to the crash map and the city page);
    - listed corners and corridors, each with a crash map picture, figures, school
      routes, priority places and any redesign note;
    - places to watch;
    - children's routes (only with `has_routes`);
    - patterns (first 8, the rest counted);
    - next steps (by place number);
    - method and limits;
    - sources.
  - `site/build.py`:
    - `City.report` comes from `report: true|false` in cities.yaml; anything else is refused.
    - `Site.changes` is `config/streets/changes.yaml`.
    - `build(..., reports=False)` and `--reports`: only with both the switch and the
      flag, `city_report_page` writes `<city>/report/index.html` plus one
      `corner-N.webp` per entry. The pictures come from `small_map` at
      `#lat,lon,18` on the undressed crash map. The city page links to the report
      only then. noindex is unchanged.
    - Sources on the report: `CRASH_CREDIT` and `OSM_CREDIT`, with a link to the
      city page for the route studies' credits, so the report fits two pages.
  - `actions/facts.py` (user decisions, 2026-12-09):
    - Weak corners (`bike <= FEW`, none severe) are no longer dropped. Up to
      `WATCH` (5) of them go to `watch`, ranked by `RouteUse.demand` (walk plus
      bike potential trips to all destinations), then by score.
    - Each watch entry has crash and child figures, `trips`, `destination_kinds`
      (new `RouteUse.kinds`), `destinations` and `heavy_use`.
    - `heavy_use`: demand > 0 and at least `heavy_use(found)`, the median demand
      over the city's stand-out corners; None without any route trips. Within-city only.
    - Weak corners beyond the cap stay in `left_out` with a reason.
    - `choose` now returns (kept, watch, left).
  - `site/cities.yaml`: `report: true` for los-altos and mountain-view. `style.css`
    gains the report and print rules.
  - `config/streets/changes.yaml`: the 2024 label is shortened; its evidence moved to
    a comment.
- Changed areas and affected producers and consumers: the facts file gains
  `watch`, `watch_rule` and `city.heavy_use_trips`, and its left_out shrinks.
  `plan_check` reads only entries.
- Verification: `make check` on the staged tree: 1,323 passed, lint and mypy clean.
  New tests:
  - `test_places_to_watch_by_walking_and_cycling`;
  - `test_the_report_page_is_written_from_the_facts_alone`;
  - `test_a_city_report_is_written_only_when_switched_on_and_asked_for`;
  - `test_a_city_report_switch_is_true_or_false`;
  - the updated `test_choose_rank_and_leave_out`.

  Both pilots were built with `--reports` and printed through headless Chrome: each
  fits two Letter pages. I also checked them at 390 px (single column, picture full
  width) and on the desktop.
- Settled decisions (do not re-report): within-city ranking only; next steps are
  process steps only; the plan check stays off the page; facts are computed in
  process by the build rather than read from facts.json, the same function; no
  language model; watch cap 5; heavy use is the median at the city's stand-out
  corners.
- Known limitations and out of scope: no publishing; the language-model narrative
  comes later; the Mountain View plan check waits for the PDF.

## Finding ledger

## Verdict, round 1

Changes required.

- **CRP-01 (confirmed)** — `src/bike_safety_ca/site/city_report.py:230`. Patterns count individual corners (`actions/facts.py:583–605`), but the report labels those counts as listed places, where a corridor occupies one place. With three corners grouped into one corridor and the same trait at all three, the report says “at 3 of the listed places” even though it lists one place. Apply the threshold and counts to corners in the wording. The omitted rows can also tie the last displayed row on corner count, so remove the claim that each omitted pattern is shared by fewer places.
- **CRP-02 (confirmed)** — `src/bike_safety_ca/site/city_report.py:120`. The corridor's typical figure is the sum across its member corners over the ranking years (`actions/facts.py:468–480`). For three comparable corners with a typical count of one apiece, the report instead says a single corner would typically see three crashes. Use the collective baseline for corridors and identify the ranking period as the period of the comparison. A corner's first and last crash dates can span fewer years than that baseline.
- **CRP-03 (confirmed)** — `src/bike_safety_ca/site/city_report.py:227,249,333`. The report prints the omitted-pattern count, school-route entry count, and total grouped entry count directly from lengths. They have no registered figure texts or missing-figure checks. In the one-corridor case the heading prints “1” even though `city.listed` refers to three individual corners. Register and render the counts with their own meanings, or omit the counts where the prose works without them.
- **CRP-04 (confirmed)** — `src/bike_safety_ca/site/city_report.py:148–154`. A matched route priority place without `why` aborts report generation with `TypeError`. The existing city page accepts missing reasons, and the facts producer's `.get()` passes through `None` for missing `why`, `tag`, or `where`. Handle the optional text when rendering so a previously accepted export can still produce its report.
- **CRP-05 (confirmed)** — `src/bike_safety_ca/site/style.css:389,402`. The unqualified `@page` margin and `footer` font size affect every page that loads the shared stylesheet, including the home, city, and guide pages when `--reports` is off. The footer font drops from 16px to 7.5pt on those pages, while the report footer is already hidden. Scope the print margin to the city report and remove the global footer override.

Reviewed only the staged snapshot against the handoff. Reproduced the corridor wording, tied pattern truncation, counts outside the figure registry, and optional-priority failure with made-up data. The print stylesheet finding follows from its selector scope.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/city-report-pages-r2/` (staged.diff against base 71e798e).
  Append the verdict as `## Verdict, round 2`.
- CRP-01: patterns are worded in corners ("at N of the listed corners", "at least
  three of the listed corners, or half of them"); the omitted ones are no longer
  counted or called less shared ("Other shared patterns are in the city's facts file").
- CRP-02: a corridor reads "Corners like these would together typically see X over
  <years>", a corner "A corner like this would typically see X over <years>",
  with the ranking's years from the facts.
- CRP-03: no counts from lengths: the lead no longer counts the places, the
  children's routes line no longer counts entries, and the omitted patterns are
  not counted.
- CRP-04: a priority place's study, tag, where and why are each optional when
  rendering, and in the de-duplication key.
- CRP-05: the global `@page` margin and footer font size are removed from the
  print rules. The report's footer stays hidden by `main.report + footer`.
- Verification: `make lint` and `make typecheck` clean; `tests/test_actions.py`
  and `tests/test_site.py` 148 passed (the report test gains the corridor wording,
  pattern wording and optional-priority checks). Both pilots rebuilt with
  `--reports` and still print on two Letter pages.

## Verdict, round 2

Changes required.

- **CRP-03 (confirmed, partly fixed)** — `src/bike_safety_ca/site/city_report.py:237–249`. The lead and children's-route prose no longer print unregistered counts. The round 1 handoff explicitly calls for the first eight patterns and a count of the rest. With nine patterns the new text sends readers to the facts file without saying that one pattern was omitted, and the site build does not ship that file. Record the omitted count in the facts and render its figure text. My round 1 wording left room to read omission as an option here. That option applies to the two incidental counts, while the pattern count is a stated deliverable.
- **CRP-04 (confirmed, partly fixed)** — `src/bike_safety_ca/site/city_report.py:152–158`. Optional route text no longer throws. The de-duplication key still treats every missing location in the same study with the same reason as the same place. I rendered two priority places from one study with distinct tags W1 and W2, no `where`, and the same reason. Only W1 appeared. The facts producer can match two distinct points in that case. Use the tag or another location identifier when `where` is unavailable, or skip de-duplication when the location is unknown.

CRP-01, CRP-02, and CRP-05 are closed. Confirmed the corridor and pattern wording with made-up facts and checked the scope of the print rules in the staged stylesheet.

## Handoff, round 3 (final round of this loop)

Implementer: bsc-implementer-4. Reviewer: bsc-reviewer. Snapshot: /tmp/bsc-review/city-report-pages-r3/ (diff against 71e798e).

- CRP-03: when there are more than 8 patterns the page now says "Only the 8 most widely shared are shown here; the crashes share other patterns too." It no longer points readers to the facts file. Test added in `tests/test_actions.py`.
- CRP-04: the dedup key falls back to the tag when `where` is missing, so W1 and W2 with the same reason both appear. Test added.

Checks run: `make lint`, `make typecheck`, `pytest tests/test_actions.py tests/test_site.py` (148 passed).

## Verdict, round 3

Changes required. This is the final round of city-report-pages-1.

- **CRP-03 (confirmed, open)** — `src/bike_safety_ca/site/city_report.py:246–256`. The handoff calls for the first eight patterns and a count of the rest. I rendered reports with nine and eleven patterns. Each listed eight rows and gave the same notice about showing only eight. The reader should see one more pattern in the first case and three more in the second, with the count supplied as figure text by the facts producer. The notice correctly avoids directing the reader to a file absent from the site, but the required count is still missing.

CRP-04 is closed. I reproduced the round 2 case with distinct W1 and W2 tags and no location text, and both places now render. CRP-01, CRP-02, and CRP-05 remain closed.

## Loop city-report-pages-2, round 1

Geoff asked for a new loop on 2026-12-09, after round 3 of city-report-pages-1 left CRP-03 open. Limits: 3 rounds and 60 minutes from 2026-12-09T19:27:36Z.

Implementer: bsc-implementer-4 (pane wF:p9). Reviewer: bsc-reviewer. Base: 71e798e. Snapshot: /tmp/bsc-review/city-report-pages-2-r1/

- CRP-03: facts now registers the figure `patterns.found` (the number of patterns found). With more than 8 patterns, the page lists the first 8 and adds "These are the 8 most widely shared of the {patterns.found} patterns found." The count is figure text from the facts producer. The test renders 11 patterns, checks that exactly 8 rows are listed, and checks the count text.
- Everything else is as accepted or closed in loop 1.

Checks run: `make check` passed (1323 tests).

## Verdict, city-report-pages-2, round 1

Changes required for city-report-pages-2, round 1.

- **CRP-03 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/facts.py:620` and `src/bike_safety_ca/site/city_report.py:253–256`. The new figure counts all patterns found. The handoff calls for a count of the patterns left after the first eight. I ran the producer and renderer with eight, nine, and eleven made-up patterns. The page correctly shows eight rows in each case and no omission line for exactly eight. With nine or eleven, it prints the total, so readers must subtract to get one or three omitted patterns. Register the omitted count in the facts producer using the same display cap as the renderer, and render its figure text.

CRP-01, CRP-02, CRP-04, and CRP-05 remain closed.

## Loop city-report-pages-2, round 2

Implementer: bsc-implementer-4. Reviewer: bsc-reviewer. Snapshot: /tmp/bsc-review/city-report-pages-2-r2/ (diff against 71e798e).

- CRP-03: facts now registers `patterns.left` instead of a total. It is max(0, patterns found - SHOWN_PATTERNS). SHOWN_PATTERNS = 8 lives in `actions/facts.py`, and the renderer's PATTERNS is that same constant. With more than 8 patterns, the page renders "{patterns.left} more pattern(s) is/are shared less widely and not listed here." With exactly 8 it renders nothing extra.
- Tests: `test_patterns_left_out_are_counted` runs the producer with 8 and with 11 made-up patterns (left 0 and 3). The page test covers 11, 9 and 8 patterns.

Checks run: `make lint`, `make typecheck`, `pytest tests/test_actions.py tests/test_site.py` (150 passed).

## Verdict, city-report-pages-2, round 2

Changes required for city-report-pages-2, round 2.

- **CRP-01 (confirmed, reopened)** — `src/bike_safety_ca/site/city_report.py:258–260` and `src/bike_safety_ca/actions/facts.py:622–624`. The omitted count is correct. The report and figure unit say the omitted patterns were shared less widely. I ran the producer and renderer with nine traits that each appeared at all three listed corners and in all nine crashes. The page showed eight and said the ninth was shared less widely, although the ordering was decided by the label alone. With eleven tied traits it makes the same claim about the three omitted patterns. Describe the count as additional patterns omitted from the report in both the page and the figure unit.

CRP-03 is closed. The snapshot correctly shows no omission notice with eight patterns, one omitted pattern with nine, and three with eleven. CRP-02, CRP-04, and CRP-05 remain closed. All 150 tests in `tests/test_actions.py` and `tests/test_site.py` passed from the snapshot.

## Loop city-report-pages-2, round 3 (final round of this loop)

Implementer: bsc-implementer-4. Reviewer: bsc-reviewer. Snapshot: /tmp/bsc-review/city-report-pages-2-r3/ (diff against 71e798e).

- CRP-01 (reopened in round 2): the page and the figure unit no longer say the omitted patterns were shared less widely, because ties are ordered by label. The page now says "{patterns.left} more pattern(s) was/were found but not listed here." The unit of `patterns.left` is "more patterns found than the 8 a report lists". Tests are updated to match.

Checks run: `make lint`, `make typecheck`, `pytest tests/test_actions.py tests/test_site.py` (150 passed).

## Verdict, city-report-pages-2, round 3

Accepted for city-report-pages-2, round 3.

CRP-01 is closed. With eight, nine, and eleven made-up patterns tied on both corner and crash counts, the producer and renderer showed eight, with omitted counts of zero, one, and three. The page omits the notice at zero and uses the appropriate singular or plural at one and three. The page and facts figure describe the omitted count without claiming the omitted patterns were shared less widely.

CRP-02, CRP-03, CRP-04, and CRP-05 remain closed. All 150 tests in `tests/test_actions.py` and `tests/test_site.py` passed from the snapshot.
