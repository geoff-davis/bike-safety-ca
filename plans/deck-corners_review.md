# Review: deck-corners

## Current state

- Status: complete (accepted round 2)
- Next action: commit and open the pull request
- Base commit: `3162f36549d154e539f3e578d0cf1058434c38ba`; snapshot: `/tmp/bsc-review/deck-corners-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `deck-corners-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634FsDQYM1r52ucUW9k9`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-16T02:55Z`

## Handoff, round 1

- Tree: `a830bae5bfd04abe6796e7e6a4928b0f60adda68`
- Tier: Standard
- Intended behavior and acceptance criteria (Geoff's feedback on the city decks merged in #400, `src/bike_safety_ca/site/deck.py`):
  1. Risky and stand-out corners are told apart at a glance: both slides carry the same two-card key (`_kinds`), each card in the crash map's own mark color (risky blue `#163e7a`, the map's risk ramp top; stand-out purple `#54278f`, the map's `UCOL`), "Expected" against "More than expected", the slide's own card lit and the other faded. Headlines are "Risky corners: where the most bike crashes are expected" and "Stand-out corners: more bike crashes than expected". The stand-out slide is now two columns like the risky one; its recorded bars are purple.
  2. No count of corners in any headline or label: the risky slide's big count and the stand-out headline's count are gone, and the routes slide no longer counts its priority places. Crash counts and the recorded-vs-usual bars stay.
  3. The hospital slide (still one) leads with ages: `most_hurt` names the age group whose rate range's low end is above every other group's high end; its bar is drawn dark and the headline reads "Ages <group> are hurt most on bikes", with its rate against all ages. Where no group is clearly highest, "Who is hurt on bikes, by age" and the all-ages rate. "Police reports miss many bike injuries" becomes the kicker.
  4. Every picture links to the live page it shows (from `/<city>/deck/`: `../crash-map.html` with the same `?view=`/`&corner=`/`#lat,lon,19` the picture was taken at, from `views`; `../routes-<slug>/map.html`; the hospital slide links `../../county/<id>/index.html`, written by the build for every county with a hospital report). Each has an "Open this map →" line; in print the line shows the address instead (`bikesafetyca.org/...`), only when the site has a URL. `Hospital` gains `county_id`.
  5. Print fix (pre-existing in #400): Chrome tests a print's media queries against its default paper, taller than wide, so `STACKED` matched and every printed slide took the phone layout. `STACKED` is now `screen and ...` for both queries.
- Changed areas: `src/bike_safety_ca/site/deck.py` (slides, `_picture`, new `_open`, `_kinds`, `most_hurt`, `_ages` lit row, STYLE, STACKED), `tests/test_deck.py`. The build (`build.py`) is unchanged; its link check (`check`, strips `?`/`#`) covers the new hrefs.
- Pattern inventory: every `_picture` call (6) now passes its link; every corner-count phrase removed (`found.risky` big number, `found.stand_out` headline, `s.priorities`); "intersection" → "corner" in the deck's slide wording (close-up headline, usual-bar label).
- Verification: `make check` | staged tree | 2013 passed | none | bsc-implementer-5. Real data (main checkout's `output/site_deck_2026-12-16`, not shown to the reviewer): rewrote all 22 cities' deck pages with this code, `build.check` on them: no problems; slide counts unchanged (8–9, Hayward 5); `most_hurt` names 10–14 for every county but San Francisco (20–24). Browser: Palo Alto slides 3, 4, 8 at 1280×800; phone at 390 px (key cards side by side, cover link readable after a color fix); printed PDF 9 pages, slide layout, each picture's address printed.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | `most_hurt` clear top / overlapping ranges / one group | `test_the_age_group_hurt_most_is_named_only_where_it_clearly_is` | caught | |
  | hospital slide without a clear group | `test_a_deck_shows_only_what_the_city_has...` (one age group) | caught | |
  | link only with picture; print URL only with `site.url` | deck test (with url); bare deck has no `<img` | caught / not exercised without url | no url: `_open` prints no `.url` span |
  | hospital link only with `county_id` | deck test | caught | |
  | `STACKED` screen-only | `test_the_keys_move_slides_only_where_one_slide_shows` | caught | |

- Settled decisions (do not re-report): wording "corners" (Geoff's word) on the deck while the map says intersections; the county hospital page is a public site page, not one of the city reports the deck must not assume; the risky picture still shows the map's numbered marks (the map's own, not a deck label).
- Known limitations: `Study.priorities` stays in the dataclass, now unused by the slides.

## Verdict, deck-corners-1, round 1

- DC-01 (confirmed, blocking) in `src/bike_safety_ca/site/deck.py:218–240,358–367,577–584`. Add `| 15–19 | none | none | none | none |` before All ages in the synthetic HOSPITAL totals table. The deck says “Ages 10–14 are hurt most on bikes” and highlights that bar. The parser discarded the unavailable rate, so the comparison covers only the two remaining groups. There is no upper bound for 15–19 to establish that 10–14 leads every group. Carry completeness from the totals table into the comparison. When a group lacks a rate, keep the available bars, use the neutral headline and all-ages figure, and omit the highlight. Test this through parsing and rendering with at least two known rates and one missing.
- All 168 deck and site tests passed. A synthetic nine-slide deck printed on nine Chrome PDF pages with the expected addresses on the six map slides and county slide. With no site URL, no print address spans were generated. I did not inspect real records.
- The code and tests matched the staged diff. Only the handoff reviewer line differed between the diff and snapshot, replacing the REVIEWER placeholder with the assigned reviewer.
- Verdict: changes required

## Handoff, round 2

- Tree: `877869fb20f054915ea70ddf0ee0b1710e25feb6`
- DC-01 fixed: `Hospital.every_age` (set by `hospital()` when every age row of the totals table has a rate); `most_hurt` returns None without it, so the slide takes the neutral headline and all-ages figure, with no bar drawn darker. Test through parsing and rendering in `test_hospital_figures_as_the_report_writes_them_and_where_it_lacks_some` (two rates and a `none` row for 15–19).
- Real data: every county's report has every age's rate (`every_age` True for all nine); named groups unchanged.
- Verification: `make lint`, `make typecheck` pass; `tests/test_deck.py tests/test_site.py`: 168 passed. Full `make check` runs again before the commit.

## Verdict, deck-corners-1, round 2

- DC-01 resolved. With two known rates and one missing, the rendered slide kept both available bars, used the neutral headline and highlighted no group. A reported zero counted as known. A range touching the leading rate prevented a highlight, while a clearly lower range allowed the correct group to be named.
- The staged diff matched the snapshot. All 168 deck and site tests passed. I checked parsing and rendering with synthetic tables and did not inspect real county reports.
- Verdict: accepted

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| DC-01 | correctness | yes | `deck.py` `hospital`, `most_hurt` | fixed | `Hospital.every_age`; `test_hospital_figures_as_the_report_writes_them_and_where_it_lacks_some` |
