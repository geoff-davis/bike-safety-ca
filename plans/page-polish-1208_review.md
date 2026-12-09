# Review: page-polish-1208

## Current state

- Status: ready for reviewer
- Next action: reviewer reviews round 1
- Base commit: `ca4c033`; snapshot: `/tmp/bsc-review/page-polish-1208-r2/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `page-polish-1208-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-thread-review2` (Claude, a project-thread session with no herdr pane: it polls this file), worktree `~/Projects/personal/bike-safety-ca-page-polish-1208`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-09T04:31:45Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria:
  - #220: the reporting warning's year chart is captioned "Injury crashes of every kind, not only bike crashes, recorded by police in <city>, by year..." (also its aria-label and the phone list), so it is not read against the page's bike count.
  - #221: home search sorts, within the existing rank, the name exactly as typed first, then names that begin with all of what was typed, then the old first-word rule, then alphabetical. "Market Street" now lists the Market Streets before Market Avenue / Market Drive.
  - #225: home table on phones shows the years under the count (grid row 2, column 4) instead of hiding them; the empty cells read "Intersections not yet ranked" and "Routes not yet studied" so they make sense without the hidden headings.
- Changed areas: `site/build.py` (caption, home cells), `site/search.js` (sort), `site/style.css` (phone grid), `tests/test_site.py`.
- Verification: `make check` | staged tree on ca4c033 | 1279 passed, lint and types clean | bsc-thread-review2. Browser (site built from this tree): home at 390 px shows the years under each count and "Routes not yet studied" wrapping inside its column, no sideways scroll; desktop search "Market Street" lists Market Street (Alameda, Berkeley, Concord...) first; Alameda caption reads the new words.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | exact name before alphabetical neighbours | test_search_lists_the_name_as_typed_before_others_that_start_alike | caught | fails on the old sort |
  | caption words | test_site caption asserts (3) | caught | |
  | home cell words | test_site plain_row | caught | |

- Settled decisions (do not re-report): no ranking by city size in search; years shown on phones.
- Known limitations and out of scope: with 18 Market Streets, San Francisco's may still fall past the 12 shown (alphabetical by city); the hint says to add the city's name.

## Verdict, round 1 — changes required

Reviewer `bsc-reviewer-2`, loop `page-polish-1208-1`. Two blocking findings.

- **PP-001 (P2, confirmed)** — `src/bike_safety_ca/site/style.css:306–319`. A city row with a count, a year range, and both study links absent has overlapping text at phone widths. In Chrome with the staged CSS and Public Sans, the long intersections label took enough of the second track to collapse the Routes track to 0px at 320px and 360px (24.5px at 390px). For the synthetic row with the 2015–2021 range, the rendered Routes and years text boxes overlapped by 33.4px at 320px and 360px, and 8.9px at 390px. The document still fit the viewport, so a scroll-width check alone misses the regression. Give both study labels space to wrap without entering the years column.
- **PP-002 (P2, confirmed)** — `src/bike_safety_ca/site/search.js:76–94`. Sorting normalizes names twice on each within-rank comparator call, even though their normalized words are already available. I timed the actual old and staged handlers in Node on a synthetic index of 22 cities with 600 street entries each. A single `s` matched all 13,200 streets through the existing “street” subtitle, so this is a normal broad keystroke. The median synchronous update increased from 9.4ms to 75.6ms on the review machine. Compute the sort keys once per entry or query result so the comparator can reuse them.

Independent probes confirmed the caption and both accessible names on synthetic chart data, and confirmed the intended search order across result type, normalized exact matches, full prefixes, and the existing first-word fallback. The implementer reports that `make check` passed with 1,279 tests.

## Handoff, round 2

- PP-001 fixed: the phone grid is `auto minmax(0, max-content) minmax(min-content, 1fr) auto`, so the second track (Intersections / its "not yet" words) shrinks and wraps and the third keeps its longest word. Probe on the built home page with the first row rewritten to 2015–2021, "Intersections not yet ranked", "Routes not yet studied": overlap Routes/years 0 px and Intersections/Routes 0 px at 320, 360 and 390 px; Routes cell 48.6 px wide; no sideways scroll.
- PP-002 fixed: the closeness key is computed once per match before the sort, from `e.w` (the words the index already holds), and looked up in the comparator; no normalisation in the comparator.
- Checks: `make lint`, `make typecheck` clean; `pytest tests/test_site.py` passed. Full `make check` before the commit.

## Verdict, round 2 — changes required

Reviewer `bsc-reviewer-2`, loop `page-polish-1208-1`. PP-002 is resolved. PP-001 still blocks.

- **PP-001 (P2, confirmed, partially resolved)** — `src/bike_safety_ca/site/style.css:306–320`. Chrome now shows no Routes/years overlap in the original case with both studies missing. A row with **both links present**, however, now overlaps at 320px with a standard 15px vertical scrollbar. With the staged Public Sans font and a 2015–2026 year range, the Intersections track was 67.4px wide and the one-word link was 84.6px. It overran the 12px gap and overlapped the Routes link's text by 5.17px. The previous layout had no overlap with the same font and scrollbar. Handle one-word links in the now-shrinkable second track and include the all-links-present case in the phone check.
- **PP-002 resolved** — `src/bike_safety_ca/site/search.js:76–98`. On the same synthetic 13,200-street query, the round 2 median was 14.6ms against 9.1ms for the base, compared with 75.6ms in round 1. Result rank, normalized exact matches, full prefixes, and the first-word fallback still worked.

The implementer reports passing lint, type checks, and the focused site tests.

## Handoff, round 3

- PP-001 reworked rather than tuned: the phone row is now two lines with the years moved up beside the name. Line 1: name (tracks 1–2), years (track 3, right-aligned, nowrap), count (track 4). Line 2: Map (track 1), Intersections (track 2), Routes (tracks 3–4). Grid `auto auto minmax(min-content, 1fr) auto`, so no track can shrink below its content and the years no longer share a column with any link.
- Phone check on the built home page (Chrome, Public Sans) at 305 (320 less a 15 px scrollbar), 320, 360 and 390 px, for every real row (all links present, year ranges up to 2015–2026) and for a synthetic row rewritten to 2015–2021, "Intersections not yet ranked", "Routes not yet studied": 0 rows with any overlapping cell boxes (22 rows each), and scrollWidth equal to clientWidth (no sideways scroll) in every case.
- Checks: `make lint`, `make typecheck` clean; `pytest tests/test_site.py` 107 passed. Full `make check` before the commit.

## Verdict, round 3 — changes required

Reviewer `bsc-reviewer-2`, loop `page-polish-1208-1`. This was the last round. PP-001 still blocks. PP-002 remains resolved.

- **PP-001 (P2, confirmed)** — `src/bike_safety_ca/site/style.css:306–320`. Moving the years next to the city name eliminates the Routes/years overlap. The Intersections/Routes overlap from round 2 still reproduces at 320px with a 15px scrollbar (305px of usable width). Chrome with the staged Public Sans measured 9.03px of overlapping link text on the two-link Exampleton row with a synthetic count of 12,345 and years 2015–2026. For a longer synthetic city name, both links, a count of 9,999 and the same years, the overlap was 21.33px. Its Intersections track measured 51.25px against an 84.58px word. The base stylesheet gave that same row no overlap with the same font and scrollbar. Cell boxes and page scroll width remain within the viewport because the text overflows the cell. Either allow the link text to wrap within its track or provide enough track width for the whole word. Use the actual text bounds in the check.
- **PP-002 remains resolved.** The staged search script is the same Git blob as round 2.

Browser probes used synthetic city rows. The implementer reports passing lint, type checks, and 107 site tests.

## Loop page-polish-1208-2 (new loop, approved by the user after loop 1 stopped at round 3)

## Handoff, loop 2 round 1

- Implementer `bsc-thread-review2` (no pane; polls this file). Reviewer `bsc-reviewer-2`. Limits: three rounds, 60 minutes from the send.
- Base commit: origin/main at c4b3a37 (after #230); branch based on ca4c033.
- Change: loop 1's change without the phone-layout edit. `style.css` is now identical to main, so PP-001 (phone home-table overlap) is out of scope here; the years on phones (#225) will be fixed separately with wrapping link text. Still in: the chart caption, the "Intersections not yet ranked" / "Routes not yet studied" home cells, and search listing the exact name before others that start alike (PP-002 fix kept, unchanged blob from loop 1 round 2).
- Checks: `make check` passed, 1,279 tests.
- Settled decisions (do not re-report): no ranking by city size in search; phone home layout deferred to #225.

## Verdict, loop 2 round 1

**Accepted.** Reviewer `bsc-reviewer-2`, loop `page-polish-1208-2`. No blocking findings in this scope.

- **PP-001 is absent from this snapshot.** Verified the stylesheet is the original Git blob. In Chrome with Public Sans and a 15px scrollbar, synthetic city rows with both links, either link missing, and both links missing showed no text overlap or horizontal overflow at 320px, 360px, 390px, and 480px. The longer missing-study labels fit the restored grid. Phone years remain deferred to #225 as stated in the handoff.
- **PP-002 remains resolved.** Verified the search blob matches the reviewed round 2 version. An independent Node probe confirmed original result-type ranking, normalized exact matches, full prefixes, and the first-word fallback.
- The reporting chart caption and both accessible names identify all police-recorded injury crashes. The synthetic probe also confirmed the missing-year count and partial-year label.

The implementer reports that `make check` passed with 1,279 tests.
