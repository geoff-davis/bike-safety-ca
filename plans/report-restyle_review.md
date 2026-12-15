# Review: report-restyle

## Current state

- Status: complete (accepted in loop report-restyle-2, round 2)
- Next action: commit, PR, merge when green
- Base commit: `1c2d8ea5d94db10acd5f35308edc941fd3af041a`; snapshot: `/tmp/bsc-review/report-restyle-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `report-restyle-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-report-restyle`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-15T18:16:49Z`

## Handoff, round 1

- Tree: `dc5c3af32219931d41ad7cd1425e5101acd459c1`
- Tier: Standard
- Intended behavior and acceptance criteria (Geoff picked these from mockups,
  2026-12-15):
  - Title band (full report and briefing): green, with the city's stand-out
    corners map beside the headline figures. `city_report._band` wraps the
    words in `<div class="bt">` and adds `<figure class="bmap">` when
    `pictures[BAND_MAP]` is set; without it, the band is as before, plus the
    wrapper. The QR code stays in the band (shown on paper only, last in the
    grid via CSS `order`).
  - The build (`build.city_report_page`) takes the band map with
    `small_map(crash-map.html, report/stand-out-map.webp, view="?view=unusual")`
    after the existing check that every listed place has its picture, and
    only when pictures were taken (a browser is at hand).
  - "What this report finds": the opening paragraph(s) (lead, boundary line,
    and in the full report the plan summary) are wrapped in
    `<section class="key">` (`_key`), with no change to their words.
  - The method paragraph ("These are the places in ...") folds into
    `<details class="how"><summary>How this list was made</summary>`. In
    print, `::details-content` keeps it visible and the summary is hidden.
  - Each place: `_bars` adds two bars after the stats (recorded vs a similar
    intersection, on one scale: recorded is 100%, similar is
    `100 * typical / recorded`, clamped to 2..100), with an `aria-label`.
    Nothing when the typical figure is missing or recorded is 0.
  - Briefing cards (`_figures(..., brief=True)`): the "Police recorded ...
    would usually have ..." sentence is replaced by `<ul class="facts">`:
    "What stands out" (the shared conflict), "School routes" (the larger of
    the walking or cycling school counts, else the schools named), "City
    plan" (named or not named in the plan). `_in_plan` leaves the briefing's
    `details` fill part, since the card now says it in short.
  - Print: the briefing's cards flow in two CSS columns so they pack. It must
    still print on two pages (`print_briefing` with its fill cutting).
- Changed areas: `site/city_report.py` (`_band`, `_bars`, `_brief_facts`,
  `_key`, `_figures`, `_brief_place`, `body`, `briefing`, `BAND_*`),
  `site/build.py` (band map picture), `site/style.css` (one appended block),
  `tests/test_actions.py`.
- Consumers: `advocate_report.py` keeps its own band markup (it gets the
  green colours through the shared CSS but no map or wrapper).
  `build.print_briefing` and the fill parts are unchanged.
- Verification: `make check` | staged tree | 1983 passed | slow deselected |
  bsc-implementer-5.
  - Browser check on a real Berkeley build (this branch's code, data from
    the main checkout, output in the implementer's scratchpad only):
    - desktop 1200 px: band with map, findings box, folded method, cards with
      bars and picture on the right;
    - phone 390 px: band stacks (words, then map), cards stack, nothing
      overflows;
    - print: the briefing prints on 2 pages with every fill part kept that fits;
      the full report prints on 9 pages.
    - No shared link to a crash applies: the crash map page is not changed.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | band with / without map | `test_the_restyled_report_and_briefing` | caught | |
  | draft note right under the band | `test_draft_reports_say_so_and_ask_for_comments` (now a regex over the band's end) | caught | |
  | bars only where a typical figure exists | `test_the_restyled_report_and_briefing` | caught | |
  | briefing drops the comparison sentence | same | caught | |
  | long briefing still two pages | `test_a_long_briefing_still_prints_on_two_pages` | caught | needed the h3 nowrap and tighter print rows |
  | band map only after the picture check | `test_a_city_report_stops_when_a_listed_corner_has_no_picture` | caught | |
  | `_brief_facts` plan line | not exercised by a test (fixture has no `plan_lines`) | not exercised | checked in the Berkeley build |

- Settled decisions (do not re-report): the design itself (Geoff chose it from
  mockups); the bar's second figure drops a leading "about"; the map's
  numbers are the crash map's own, so its caption does not claim list order.
- Known limitations and out of scope: the residents' report keeps its own
  band layout. A parallel PR (#392) changes one sentence in `_limits`; it
  does not touch these lines.

## Verdict, report-restyle-1, round 1

- RRS-01 (confirmed, blocking) in `site/style.css:571–594`. With pictures retained by print_briefing, the desktop briefing puts two cards across but still reserves 240 px for each picture. At 1200 px in Chrome, a 473 px card leaves 177 px for a comparison whose fixed tracks and gaps need 210 px. Both bars measure 0 px and the number overlaps the picture by 15 px. At 950 px the overlap is 51.5 px. Use the three-place fixture in test_the_restyled_report_and_briefing with pictures for every entry and measure .cmp i and .cmp b against a.pic. Stack the image or use one card per row when space is insufficient.
- RRS-02 (confirmed, blocking) in `site/city_report.py:553–557`. With the street-only plan fixture from `tests/test_actions.py:2653–2678`, entries["corner.1"] is empty but street["corner.1"] names Oak St. The briefing says “Not named in the Made-up Plan.” The full report correctly says the plan names the street without specifying where. Preserve that third case on the card when there is no direct match, and test all three outcomes.
- RRS-03 (confirmed, blocking) in `site/city_report.py:521–562,2533–2539,2666–2694` and `site/style.css:596–632`. The new facts and band map remain after all optional content is cut. Chrome's build.print_briefing stops with “the briefing prints on 3 pages, not 2”. Use test_a_long_briefing_still_prints_on_two_pages with its ten names and reporting note. Add a 900 × 600 band image, an empty entries mapping for Town Bicycle and Pedestrian Plan, and on every card 210 modeled walking trips plus 3 shared crashes with conflict “cyclist going straight; car or truck right turn, same direction”. Exercise the fallback with populated cards and ensure the build preserves all ten names, method and sources on two pages.
- The staged diff matched the snapshot. All 293 tests in test_actions and test_site passed. Additional synthetic Chrome checks confirmed the method prints and reproduced the layout failures.
- Verdict: changes required

## Handoff, round 2

- Tree: `5e7046a2f6d667835d4c495a6cb65051ecddbc3b`; snapshot: `/tmp/bsc-review/report-restyle-r2/`
- RRS-01 (fixed): the bar rows' tracks are now
  `minmax(84px, 150px) minmax(40px, 1fr) max-content`, so a narrow card
  shrinks the label before the bar, and the figure never overlaps. A
  briefing whose cards have pictures (`ol.corners:has(a.pic)`) shows one card
  per row on screen, so the 240 px picture has room.
- RRS-02 (fixed): `_brief_facts` keeps the full report's three cases: named
  in the plan; the plan names the street but not where along it (from
  `plan_lines["street"]`); not named. New test:
  `test_a_briefing_card_says_what_the_plan_says_of_its_place`.
- RRS-03 (fixed): the band map and the cards' facts are now fill parts
  (`bandmap`, `facts`), first in `FILL` so they are kept before the others
  when they fit. `_band(..., cut=True)` marks the map only in the briefing;
  the full report has no fill markers (asserted). The band's map layout is
  keyed on `:has(> figure.bmap)`, not a class, so a cut map leaves the plain
  band. `test_a_long_briefing_still_prints_on_two_pages` now has your case: a
  900 × 600 band image, a plan with no entries, and 210 walking school trips
  on every card. It prints on two pages.
- Checks: `make lint`, `make typecheck`, `tests/test_actions.py` and
  `tests/test_site.py` (294 passed). The full `make check` runs before the
  commit.

## Loop report-restyle-2

- The first loop expired at round 2 with no verdict, because round 2 was sent
  after the 60-minute expiry. Geoff has a standing yes for new Codex loops on
  report work (memory: report review standing yes), so this loop starts fresh.
- Loop ID and round: `report-restyle-2`, round 1 of at most 3
- Implementer: `bsc-implementer-5` (Claude), pane `wF:p9`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`; lock retaken 2026-12-15T19:20Z
- Expires (UTC): `2026-12-15T20:20:54Z`
- Snapshot: `/tmp/bsc-review/report-restyle-r2/`, Tree
  `5e7046a2f6d667835d4c495a6cb65051ecddbc3b`. It is the same as
  "Handoff, round 2" above: please verify the RRS-01, RRS-02 and RRS-03 fixes
  described there, and anything else in the change.

## Verdict, report-restyle-2, round 1

- RRS-01 through RRS-03 resolved in the original reproductions. At 950 and 1200 px the briefing bars are visible and the figures clear the picture. The street-only match now agrees with the full report. With the map, long names and all three facts supplied, print_briefing produced two pages containing all ten names, the method and sources. It retained the band map and cut the card facts.
- RRS-04 (confirmed, blocking) in `site/style.css:581` and `site/city_report.py:504–520`. The two rows must share a scale. Each row independently sizes its last track to max-content, so different number widths change the length available to the bar. With 5 recorded and 2.5 for the similar intersection, Chrome at 1200 px measured 345.98 px and 166.98 px for the two .cmp i elements. The second should be 172.99 px. At 780 px the ratio falls to 47.6% instead of 50%. Give both rows the same numeric track, for example via a shared parent grid with subgrid, and test actual bar widths with unequal-length labels.
- Nonblocking observation on the new fill behavior in `site/build.py:4102–4103` and `site/city_report.py:632`. Builds without printing always remove every card's facts, even for short briefings. That includes the shared conflict previously shown in the lead sentence. Consider retaining these on screen with a print-only fallback if the HTML briefing should show them.
- The staged diff matched the snapshot. All 294 tests in test_actions and test_site passed. Additional checks used synthetic reports in Chrome.
- Verdict: changes required

## Handoff, loop 2 round 2

- Tree: `c8e9ef461b03fa4c141e5fdcee052440b96732a6`; snapshot: `/tmp/bsc-review/report-restyle-r3/`
- RRS-04 (fixed): every track of a bar row is now a fixed length, so
  nothing depends on the row's content. On screen this is
  `minmax(84px, 150px) minmax(40px, 1fr) 3.2em`; on a phone,
  `120px minmax(40px, 1fr) 3.2em`; in print, as before, fixed inches. Two rows
  of one card therefore give their bars the same length. New test
  `test_the_two_bars_of_a_place_share_one_scale` reads `style.css` and fails
  on any content-sized track (`max-content`, `auto`) in a `.cmp .row` rule. It
  checks the rule, not a measured width: please confirm the 5 vs 2.5 case in
  Chrome.
- Nonblocking observation (deliberately unchanged): a build without printing
  removes every fill part, the facts included. That is how the existing parts
  have always behaved (`build.py`, no browser means no print to fit). Real
  builds print, so they keep whatever fits.
- Checks: `make lint`, `make typecheck`, `tests/test_actions.py` and
  `tests/test_site.py` (295 passed).

## Verdict, report-restyle-2, round 2

- RRS-04 resolved. In Chrome the 5 and 2.5 bars measured 309.20 and 154.59 px at 1200 px, and 116.20 and 58.09 px at 390 px. Both the briefing and full report kept the half-width ratio within 0.01 px at 320, 390, 701, 780, 950 and 1200 px. RRS-01 through RRS-03 remain resolved. The long synthetic briefing printed on two pages with all ten names, method and sources.
- RRS-05 (confirmed, nonblocking) in `site/style.css` at `.report table.along`. In the synthetic full report at a 320 px frame width, the cross-street table extended to x=327 px with 305 px of usable width. The same table also exceeded the available width with the earlier styles. The 390 px check passed. The documented omission of optional card facts from builds without printing remains unchanged.
- All 295 tests in test_actions and test_site passed. The staged diff matched the snapshot and I verified the tree hash independently. No blocking findings.
- Verdict: accepted

## After acceptance

- RRS-05 (nonblocking, unchanged here): the corridor cross-street table can
  overflow a 320 px screen, as it did before this change. Its recommended
  home is a follow-up issue.
