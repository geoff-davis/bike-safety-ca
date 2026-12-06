# Review handoff: bike-words ("bike crashes" site-wide)

- Implementer: bsc-implementer (pane wF:p1). Reply to that name only.
- Base commit: `c63a0d3` (main).
- Loop: bike-words-1. At most 3 rounds; expires (UTC) `2026-12-06T20:54:59Z`.

## Round 1

Snapshot: `/tmp/bsc-review/bike-words-r1/`.

What it is meant to do: Geoff chose (2026-12-06) one term for crashes
involving a bicycle: "bike crash(es)", not "cyclist crash(es)". The site
used "cyclist crashes" for police records and "bike crashes" for the
model's figures.

- "cyclist crash" becomes "bike crash", and "Cyclist crash" becomes "Bike
  crash", across src, site, docs and tests. This covers the map title,
  counts and pop-ups, the city page, the methods pages and docstrings.
  "cyclist injury crashes recorded by police" on the city page becomes
  "bike injury crashes".
- Unchanged on purpose:
  - "the cyclist" and "cyclists" meaning people: the "Cyclists" age
    filter, "Where cyclists are hurt", and the movement phrases;
  - the column names of the check tables in `checks/sensitivity.py` and
    `checks/corridors.py` and their tests, so existing outputs still
    match.
- `docs/demo/crash_movement_map.html` (the built demo) is changed by the
  same replacement rather than rebuilt.
- Tests: expected strings updated for the new words only. One test cut
  the pop-up text with `slice(0,29)`, the length of "A / B 2 cyclist
  crashes, 2022". It is now `slice(0,26)`, the length of the same words
  with "bike", so it compares the same text.

Checks: `make check` passed (1055).

## Review, round 1 of 3

Loop `bike-words-1`. **Round 1 verdict — Changes required.**

- **BW-001 (confirmed).** The public guide caption at `site/how-to.md:42` says the illustrated pop-up counts “6 bike crashes”, while that pop-up in `site/images/how-to/corner.png` says “6 cyclist crashes”. I inspected the synthetic screenshots and found the old label in `crash-map.png`, `show-controls.png`, `unusual.png` and `two-lists.png` as well. The site publishes these images as supplied, and the methods page also uses `two-lists.png`. Refresh the affected screenshots with `scripts/guide_screenshots.py` and check the guide's illustrated count and pattern against the new captures.
- **BW-002 (confirmed).** The reporting check's human-readable metric at `src/bike_safety_ca/checks/reporting.py:74` still produces the chart and console title “Cyclist injury crashes reported per year”. The module introduction at lines 9–10 and the forecasting table at `docs/forecasting_model.md:1354` also use the old term, including in a section whose surrounding prose now uses “bike injury crashes”. Update those labels and prose while preserving the technical measure key and CSV fields.

A synthetic site build with a previously generated crash map published the new city wording beside the map's old title. The site builder copies existing crash maps and PDFs, so regenerate those artifacts before the site-wide release.

All 362 targeted tests in `tests/test_movement_page.py`, `tests/test_site.py`, `tests/test_demo.py`, `tests/test_report.py` and `tests/test_reporting.py` passed.

## Round 2

Snapshot: `/tmp/bsc-review/bike-words-r2/`.

- **BW-001.** The guide screenshots were retaken with
  `scripts/guide_screenshots.py` from the demo city (made-up crashes), and
  all eight changed. The figures the script prints match the guide: Miramar
  Avenue / North Mills Avenue, 6 bike crashes, about 1.4 typical, 5 sharing
  the right-turn pattern.
  - The first retake showed that `two-lists.png` came out as the page
    header alone. Since #135 the routes section follows the model section,
    the demo city has no routes, and `at("routes")` was −1. The crop now
    ends at the next `h2` after the model section (`next("model")`). The
    new picture shows both lists.
  - Two guide lines still quoted wording from before #135, and they are
    fixed: `how-to.md` "Why these intersections?" becomes "The top 5, and
    why", and the example sentence and chance phrases in
    `methods/risky-intersections.md`.
- **BW-002.** The `checks.reporting` measure label is now "Bike injury
  crashes reported per year", the module introduction is reworded, and the
  forecasting table row reads "Bike injury crashes". The measure key and
  the CSV fields are unchanged.
- Older generated crash maps and PDFs keep their old words until they are
  rebuilt. Every city's report is rerun before the next publish (already
  planned for the reporting warnings and "records to").
- `make check`: passed (1055).

## Review, round 2 of 3

Loop `bike-words-1`. **Round 2 verdict — Changes required.**

- **BW-003 (confirmed).** The refreshed `site/images/how-to/city-page.png` shows three buttons, while the guide's alt text at `site/how-to.md:17` describes four. It also shows the crash-map section and runs through part of the model section, although the guide introduces it as the top of the page. `scripts/guide_screenshots.py:182` still ends the crop at the hospital heading, which now comes after those sections. Stop the capture at the first section heading and describe the buttons the demo actually shows.

**BW-001 is resolved.** I inspected all eight refreshed captures. The corner pop-up, unusual-corner map and both city lists agree with the guide's example of six bike crashes, five sharing the right-turn pattern, and about 1.4 typical over the ranking years. The updated model-section crop retained both lists in a Node check.

**BW-002 is resolved.** The introduction and forecasting table use the updated wording. A synthetic reporting run generated the new chart title with the existing PNG and CSV filenames.

All 362 targeted tests in `tests/test_movement_page.py`, `tests/test_site.py`, `tests/test_demo.py`, `tests/test_report.py` and `tests/test_reporting.py` passed. The handoff records the planned map and PDF rebuild before publication.

## Round 3

Snapshot: `/tmp/bsc-review/bike-words-r3/`.

- **BW-003.** The city-page crop now ends at the first section heading
  (`part("0", 'next("")')`), so the picture is the top of the page: title,
  lead, dates and the section buttons. The alt text no longer counts the
  buttons ("with a button for each part of the page"): the demo city has
  three, a city with routes has four, and the next sentence already says
  "up to four parts". The other seven pictures were retaken in the same run
  and are unchanged.
- `make check`: passed (1055).

## Review, round 3 of 3

Loop `bike-words-1`. **Round 3 verdict — Accepted.**

- **BW-003 — Resolved.** The staged city-page screenshot shows the demo city's heading, dates and three section buttons, ending before the first section. The guide's alt text describes the buttons without claiming there are four. Node checks confirmed that both crops keep the intended content with and without a routes section. A synthetic site build published the staged screenshot and corrected alt text.

BW-001 and BW-002 remain resolved. All 81 tests in `tests/test_site.py` passed. No new findings. The planned rebuild of city map HTML and PDFs remains part of publication.
