# Review handoff: page-text (#132, city page and PDF text)

- Implementer: bsc-implementer (pane wF:p1). Reply to that name only.
- Base commit: `88d9b5a` (origin/main, after #134). Branch `page-text`.
- Loop: page-text-1. At most 3 rounds; expires (UTC) `2026-12-06T20:14:58Z`.

## Round 1

Snapshot: `/tmp/bsc-review/page-text-r1/` (`staged.diff`, `tree/`).

What the change is meant to do (issue #132, from the UX review of
2026-12-06; Geoff asked for these to be fixed before the next publish):

1. **Test claim (U4).** `ranking.UNUSUAL_TESTED` now cites the final test
   in the model write-up, section 5.6, criterion A1: 37 cities, 3.10 times
   (2.48 to 3.76), rounded to "3.1 times, between 2.5 and 3.8". The old
   text cited a 23-city check.
2. **Plain sentences.**
   - `ranking.TESTED` was garbled; it is rewritten.
   - New `ranking.estimates(years)` is shared by the city page and the
     printed list. It names the model's real inputs (car crashes, bike
     crashes along the streets, the corner's own) instead of "traffic,
     street design and crash history". It replaces "at the rate of
     <years>" with ", all recorded in <years>".
   - "(street-length model)" is gone from the list. `site._estimates` is
     removed.
3. **Two "expected" figures (U3).** The unusual corners' background is now
   "typical for a corner like it". `stands_out(row, years)` dates the
   count and the background when it knows the years. The city page says
   these are counts over those years, not the per-10-year figure. "Very
   likely / likely more than chance" becomes "Very unlikely / unlikely to
   be chance alone", on the page and in the map's key.
4. **Road classes.** The "what the model saw" text maps arterial and
   collector to plain words (`ranking.ROAD_WORDS`). The made-up example on
   the methods page matches.
5. **Page order (F3).** The county hospital section and its button now come
   after the crash map, the risky intersections and the routes.
6. **Records month and credit (F4).**
   - `report summary` writes `<scope>_records.csv`: the first and last
     month of the injury crashes, as YYYY-MM.
   - `site.records_to` takes the later of the area's and the city's
     months.
   - The page's dates line adds "records to <Month YYYY>", and a new line
     says "To credit this page: …" (`site.cite`).
   - The crash map's three credit lines add ", records to <Month YYYY>"
     (`movement.records_to`, from all the crashes read for the map). The
     demo city gets none.
7. **"Predicted risk" (U5).**
   - The risk map PDF is published as `<files>-risky-intersections.pdf`.
     A Cloudflare `_redirects` line per city sends the old
     `<files>-predicted-risk.pdf` address to the new one with a 301.
   - A folder may still hold a copy under the old prefixed name.
   - "predicted-risk" stays reserved as a framing name, so a framing
     cannot take the old address.
   - The model write-up's title drops "forecasting"; the file name and
     links are unchanged.
8. **County reports.**
   - One line near the top says why some figures are ranges
     (`profile.RANGES`).
   - The e-bike admission point, when its range holds 1, now reads "Too
     few cases to tell whether …" (`profile.admitted_point`).

Expected values changed in tests, each because the wording changed on
purpose: the unusual corners' text, the estimate sentence, the road words,
the section order, the summary file list (now with `records`) and the
published PDF name.

Checks: `make check` passed (1053). The site was built from the real
outputs to a scratch folder and the Oakland text read. "Records to"
appears only once the reports are rerun, which the publish will do.

Not in this change (for Geoff): which name for the route studies, and
whether to say "cyclist crashes" or "bike crashes" everywhere.

Settled decisions: names as sent to walkbike ("Risky intersections",
"Expected bike crashes per 10 years", "Corners with unusually many
crashes"). Keep "a rate for comparing corners".

## Review, round 1 of 3

Loop `page-text-1`. **Round 1 verdict — Changes required.**

- **PT-001 — Blocking, confirmed.** `src/bike_safety_ca/report/ranking.py:53–56`. Criterion A1 divides 84 crashes recorded at the listed corners by approximately 27 from their model backgrounds. The new city-page sentence says the listed corners recorded 3.1 times as many crashes “as corners like them,” which presents the denominator as records at a comparison group. Use the methods page's description of 3.1 times what the backgrounds would give, with 2.5 to 3.8 allowing for chance.
- **PT-002 — Blocking, confirmed.** `src/bike_safety_ca/report/ranking.py:339–348` and `src/bike_safety_ca/site/build.py:899–903`. The shared estimate paragraph says the model gives each corner an expected count, and the print now removes the method label for fallback rankings too. A synthetic hand-built blend with all expected counts missing published this assurance on both the city page and the printed list. Its rows correctly had no estimates. Describe the fallback ranking without promising an expected rate when there are no estimates.
- **PT-003 — Blocking, confirmed.** `src/bike_safety_ca/site/build.py:575–580`. The unusual-corners paragraph always contrasts its counts with a risky-intersections rate per 10 years. A synthetic older ranking without `first_year` or `last_year` published that sentence on the same page as raw risky-intersection estimates “over the years used.” The sentence also refers to “those years” without naming any. Use the per-10-years comparison only when the ranking period is known.
- **PT-004 — Blocking, confirmed.** `src/bike_safety_ca/site/build.py:981–986`. The moved hospital section still refers to “the police counts below.” In the built city page the crash counts are above it. Update the reference to match the new page order.

All 353 targeted tests in `tests/test_site.py`, `tests/test_movement_page.py`, `tests/test_report_ranking.py`, `tests/test_hospital_profile.py` and `tests/test_commands.py` passed. A synthetic build verified the legacy prefixed PDF publishes at the new path with its redirect entry, older summaries omit the month, and the map emits the records month in all three credit locations.

## Round 2

Snapshot: `/tmp/bsc-review/page-text-r2/`.

- **PT-001.** `UNUSUAL_TESTED` now reads "went on to record 3.1 times the
  bike crashes the model judged typical for them (between 2.5 and 3.8
  times, allowing for chance)". That is the methods page's measure,
  recorded against background, in the page's own word for the background.
- **PT-002.** New `ranking.has_estimates(table)` checks for any numeric
  `expected_bike_crashes`. `estimates(years, estimated)` describes the
  blend without promising a count: "too few bike crashes here to fit the
  crash model … The blend gives an order, not an expected count."
  `markdown()` passes `has_estimates(table)`. The city page passes
  `site.estimated(city)`, read from the ranking file.
- **PT-003.** The sentence setting the unusual corners' counts apart from
  the figure per 10 years now appears only when the ranking's years are
  known. It names the years instead of saying "those years".
- **PT-004.** "the police counts below" becomes "above".
- New tests:
  - a blend ranking in the printed list and on the city page;
  - an undated ranking with a background, where the per-10-year sentence
    is absent;
  - the hospital text saying "above".
  All fail without these fixes.
- `make check`: passed.

## Review, round 2 of 3

Loop `page-text-1`. **Round 2 verdict — Changes required.**

- **PT-001 — Resolved.** The city page identifies the denominator as the model's typical count and explains what the interval allows for.
- **PT-002 — Still blocking, confirmed.** `src/bike_safety_ca/report/ranking.py:152–157`. The city page and printed list now correctly omit the expected count. Their fallback copy always says “There were too few bike crashes here to fit the crash model.” The production ranker also uses the blend when fitting fails with enough crashes. I mocked a convergence failure on 115 training crashes, above the model's 100-crash threshold, and rendered its fallback ranking. Both outputs attributed that fallback to too few crashes. State that a fitted model could not be used, or give the reason only when the recorded fallback reason supports it.
- **PT-003 — Resolved.** A synthetic older ranking without years displayed raw estimates and omitted the per-10-year comparison. Adding ranking years restored the dated comparison.
- **PT-004 — Resolved.** The built hospital section points to the police counts above it.

All 355 targeted tests in `tests/test_site.py`, `tests/test_movement_page.py`, `tests/test_report_ranking.py`, `tests/test_hospital_profile.py` and `tests/test_commands.py` passed. The additional checks used synthetic fixtures.

## Round 3

Snapshot: `/tmp/bsc-review/page-text-r3/`.

- **PT-002.** The blend sentence no longer gives one reason. It now reads
  "The crash model could not be fitted here (too few bike crashes, or the
  fit failed), so corners are put in order by a hand-built blend …". That
  matches the methods page: the blend is used with fewer than 100 bike
  crashes or when the fit fails. The printed list and the city page share
  this sentence. The two blend tests now assert it.
- `make check`: passed (1055).

## Review, round 3 of 3

Loop `page-text-1`. **Round 3 verdict — Accepted.**

- **PT-002 — Resolved.** Synthetic renders of the city page and printable list describe both a fit that failed with 115 training crashes and a below-threshold ranking without asserting which cause applied. Both outputs explain that the fallback gives an order with no expected counts. A ranking with estimates still describes its rate per 10 years.

PT-001, PT-003 and PT-004 remain resolved. All 355 targeted tests in `tests/test_site.py`, `tests/test_movement_page.py`, `tests/test_report_ranking.py`, `tests/test_hospital_profile.py` and `tests/test_commands.py` passed. No new findings.
