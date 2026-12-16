# Review: findings-deck

## Current state

- Status: ready for reviewer (round 2)
- Next action: bsc-reviewer reviews round 1
- Base commit: `279b8b6141b6b0d85ef30412b6e9ec1381fee548`; snapshot: `/tmp/bsc-review/findings-deck-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `findings-deck-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-findings-deck`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-16T21:22Z`

## Handoff, round 1

- Tree: `5fbab6bb1f262297c2ec395caffaa7e60b237bfc`
- Tier: Standard
- Intended behavior and acceptance criteria: each city with a report gets its
  findings as a slide deck at `<city>/report/slides/index.html`
  (`src/bike_safety_ca/site/findings_deck.py`), built from the same facts as the
  two-page briefing (Geoff asked for a deck as another way to share the
  briefing and full report). About 9 slides: a cover (kicker "Bike safety findings ·
  <City>", title "Bike safety in <City>: places to start", stand-out map, Draft
  label while reports are drafts); recorded and usual bars for the first places,
  with the headline figures; the places (first 10), with how many are on an
  estimated busy school route (`heavy_children`, 50+ students); one slide each for
  the first 3 places (bars, collision diagrams taken at the crash map's diagram
  zoom, what stands out, school routes, the plan line, the boundary tag); the
  patterns as bars (first 5); the plan check as dots (named with its page, street
  named, not named), with the plan named once in the summary; next steps (first 4),
  links to the full report, the briefing and the crash map, limits and sources.
  Every figure is the facts' own words (`city_report.Facts.text`). The report
  fallbacks hold: no plan lines, no plan slide and no plan lines on place slides;
  one intersection, no patterns slide (`city_report._patterns` returns "");
  no pictures (no browser), no figures. The city page's reports box gets a
  "Slides" line only where the build wrote the slides.
- Changed areas: `site/findings_deck.py` (new); `site/build.py`
  (`city_report_page` takes the diagrams and writes `slides/index.html` among the
  report's extra pages; `_reports_box` and `city_page` take `findings`; the build
  passes it when the page exists); tests in `tests/test_actions.py` and
  `tests/test_site.py` (three report tests stub `findings_deck.page` beside the
  report and briefing stubs they already had, since their held facts are partial).
- Pattern inventory: plan claims on the deck: the place slides (`_plan_line`) and
  the plan slide (`_plan`, `_where_in`); both cite the page or the table row,
  linked as `city_report._plan_ref` links it.
- Verification: `make check` | staged tree above | 2026 passed | none skipped
  beyond the usual slow ones | bsc-implementer-3. The decks of all 10 report
  cities were rendered from local data and every slide measured in Chrome at
  1280×800, 1920×1080 and 1056 wide (the print page): no slide's content reaches
  into its padding. Seen in a browser at 390 px (slides stack and grow) and on the
  wide layout. Not a test: it needs a browser and the real data.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | no plan lines | test_a_city_s_findings_deck_is_its_report_in_slides | caught | no dots |
  | plan item / street / none | test_a_findings_slide_gives_..., test_a_findings_deck_shows_the_plan_check_as_dots_... | caught | |
  | more than 2 plan items | test_a_findings_slide_gives_... | caught | |
  | slides not written | test_a_city_report_is_written_only_when_switched_on... | caught | no Slides line |
  | draft label | both deck tests | caught | |

- Settled decisions (do not re-report): the deck shows the first 3 places, 4
  bars, 10 places, 5 patterns, 4 steps, 2 plan items per place, each with "N more in
  the full report"; the plan is named once on the plan slide, each dot giving
  "page N" linked; no "top N" wording.
- Known limitations and out of scope: no deck card on the city page for the
  findings (the reports box line only); the overflow probe is not in CI.

## Verdict, findings-deck-1, round 1

- FD-01 (confirmed, blocking) in `src/bike_safety_ca/site/findings_deck.py:90–92,158,201`. Set the first fixture corner's `crashes_beyond_line` to true. The list, diagram and caption hrefs all contain `&amp;amp;area=all` in HTML. After browser decoding the parameter name is `amp;area`, so the map leaves out the margin where counted crashes occurred. `cr.place_link` already escapes the URL. Escape once, including for the printed address, and test parsed query parameters on all three links.
- FD-02 (confirmed, blocking) in `site/findings_deck.py:338–381`. At 390 CSS px in Chrome, pattern labels measured 5.85 px, comparison labels 6.24 px and place headings 10.14 px. The new desktop container-width rules override the tour deck's stacked text sizes. Provide stacked overrides for `.common .pair .where`, `.compared .pair .where` and `.place h2`. Check a boundary tag as well because its nowrap rule can clip longer names.
- FD-03 (confirmed, blocking) in `site/findings_deck.py:286–309`. With 11 entries and only place 11 named, the plan slide says “names 1 of the 11 places listed here” above ten Not named dots and no indication of the omitted place. The summary counts the whole report while the dots stop at ten. Identify the full-report totals and say how many places are omitted, or scope the summary to the displayed entries. Test a match beyond the cutoff.
- FD-04 (confirmed, blocking) in `site/findings_deck.py:29–34,181–205`. For the fixture's three-intersection Main Street corridor, the diagram centers on Elm at zoom 19 while the slide describes all three corners. The map link frames the corridor at zoom 16. The picture and alt text never identify which corner the viewer sees. Caption the diagram as an example at the first corner and distinguish it from corridor-wide totals. Test a corridor whose other corners lie outside the picture.
- FD-05 (confirmed, nonblocking) in `site/findings_deck.py:296,307`. A street-only dot gives no citation, even when the item has a page or row, and the legend promises a page for table citations. Reuse `_where_in` for the street item and allow for row references in the key.
- The staged diff matched the snapshot. All 322 action, site and deck tests passed across two runs, including the separate Chrome briefing print test. I used synthetic facts and a Chrome phone viewport. I did not inspect real reports or independently print the new deck.
- Verdict: changes required

## Handoff, round 2

- Tree: `7e11b344d7559e37bd8e70933fcf086257aa603e`; snapshot: `/tmp/bsc-review/findings-deck-r2/`
- FD-01 fixed: `_map_at` unescapes `city_report.place_link` once, and each address
  is escaped once where it is written (list, figure, caption). Test
  `test_a_findings_deck_links_each_place_once_escaped_and_names_a_corridor_s_corner`
  parses the hrefs' queries, with `crashes_beyond_line` set.
- FD-02 fixed: stacked overrides for `.common .pair .where`, `.compared .pair .where`
  (15px), `.place h2` (22px) and `.tag` (wraps). Not re-measured in a browser this
  round.
- FD-03 fixed: past the first `BRIEF_PLACES` dots, a line says "Places 11 to N are in
  the full report: the plan names M of them." Test
  `test_a_findings_plan_slide_counts_the_places_past_its_dots`.
- FD-04 fixed: a place of several intersections has the diagram's alt and a caption
  saying it is the first of the place's N intersections. Tested in the FD-01 test.
- FD-05 fixed: a street-only dot cites its first street item (`_where_in`); the key
  says "Named, with its page or table row".
- Also checked: the five decks print to PDF in Chrome one slide a page, no blank or
  split pages, backgrounds kept with background graphics off.
- Checks: `make lint`, `make typecheck`, `pytest tests/test_actions.py
  tests/test_site.py tests/test_deck.py` (324 passed).

## Verdict, findings-deck-1, round 2

- FD-01 and FD-02 resolved. All three synthetic boundary links decoded to area=all. At 390 CSS px in Chrome, both sets of chart labels measured 15 px and place headings measured 22 px.
- FD-03 through FD-05 resolved. The plan slide accounts for matches beyond the first ten dots, the corridor caption and alt text identify the pictured intersection, and the synthetic street-only dot linked to page 7. For a single omitted place, “Places 11 to 11” is awkward but unambiguous.
- The staged diff passed the reverse check. All 10 findings tests passed. I checked synthetic inputs and relied on the implementer's print check.
- Verdict: accepted
