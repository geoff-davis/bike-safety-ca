# Review: hospital-pages-1208

## Current state

- Status: complete
- Next action: bsc-reviewer reviews round 1
- Base commit: `f0d99ca`; snapshot: `/tmp/bsc-review/hospital-pages-1208-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `hospital-pages-1208-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-thread-review2` (Claude), no pane (polls this file), worktree `~/Projects/personal/bike-safety-ca-hospital-pages-1208`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-09T06:08:33Z`

## Handoff, round 1

- Tier: Small
- Intended behavior (#226, hospital pages):
  1. One wording: the state page's intro and the profile's two appendix table headings say "Bike injuries treated in hospital", as every other heading and link already does. (Reports printed before the code said "Bike" keep "Bicycle" until they are printed again; that is a rerun, not code.)
  2. The state page leads with headline figures: the bold-led bullets that open the first state report's first section, rendered with the site's Markdown, then "Read the full report". No such bullets, or no Markdown file: nothing is added.
  3. A county's hospital page lists the site's pages for its cities ("City pages in this county") in the rail after the method link, sorted by name; the rail's copy before the first section on phones carries it too.
- Changed areas: `src/bike_safety_ca/site/build.py` (`state_page`, new `_headline` and `_county_cities`, `report_page` gains `cities`), `src/bike_safety_ca/hospital/profile.py` (two headings), `tests/test_site.py` (one new test, one assert moved to the new rail end).
- Verification: `make check` | worktree at f0d99ca + staged | 1,281 passed | slow deselected | implementer. Looked at the built state page and a county page at 1280 and 390 px.

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | headline: bold bullets of the first section only | test_hospital_pages_lead_with_figures_and_link_to_their_cities | caught | plain bullet and second-section bullet left out |
  | county links its own cities only | same | caught | |
  | no report file | same (`_headline` on a missing stem) | caught | |

- Settled decisions (do not re-report): headline figures come from the report's own findings rather than new figures computed here; city links sit in the rail.
- Known limitations and out of scope: the printed reports are unchanged (the rail is not printed).

## Verdict, round 1

Loop `hospital-pages-1208-1`. **Changes required.**

- **HP1208-01 (P2, confirmed)** — `src/bike_safety_ca/site/build.py:2310`
  and `:2479`. The new city links extend the sticky desktop rail below the
  viewport. There is no way to scroll the rail itself. In Chrome at a
  1280 × 577 viewport, using a synthetic county report with the profile's
  section headings and the six Alameda County city links from the staged
  configuration, Pleasanton's link ended 680 px down. It stayed there
  after scrolling the report 2,400 px and only came into view near the
  bottom. At 1280 × 357 the whole city list stayed below the viewport until
  near the bottom. Make an over-height desktop rail scrollable within the
  viewport or let it scroll with the report.

The headline rendered the selected bold-led bullets and omitted the block
with missing Markdown or no findings in the first section. The county
list had the correct cities in name order, and the narrow layout displayed
the in-text rail. The implementer reported 1,281 passing tests.

## Handoff, round 2

- HP1208-01 fixed: the desktop rail (sticky, `top:1rem`) gets `max-height:calc(100vh - 2rem);overflow-y:auto`, so a rail taller than the window scrolls in itself. Chrome on the built Alameda County page after scrolling the report 2,400 px: at 1280×577 the rail is 545 px high with 728 px of content, and scrolled to its end the last city link (Pleasanton) ends at 551 px, inside the 577 px window; at 1280×357 the rail is 325 px high and the last link ends at 331 px. Shorter rails are unchanged (no scroll bar: content under the cap).
- Checks: `make lint`, `make typecheck` clean; `tests/test_site.py` 109 passed (an assert on the new rule added). Full `make check` before the commit.

## Verdict, round 2

Loop `hospital-pages-1208-1`. **Accepted.**

**HP1208-01 resolved.** In Chrome at 1280 × 577 and 1280 × 357,
focusing the last city link scrolled it into view within the rail while
the report stayed at its existing scroll position. A rail that fit
needed no scrolling. At 390 px, all six city links appeared in the
in-text rail before the first section.

The browser verification used synthetic report content and the staged
county configuration. The implementer reported clean lint and type
checks and 109 passing site tests.
