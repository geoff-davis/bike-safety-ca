# Review: guide-links-3

The rest of #86 that is code: the crash map's link to the guide, definitions at
its age and year filters, and the guide link in the city page's risky
intersections section.

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `8d0088e`; snapshot: `/tmp/bsc-review/guide-links-3-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `guide-links-3-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-guide-links-3`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-05T04:14Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria (issue #86, "Left" in its status):
  - The crash map links to the guide: its bar's "How to use" opens
    `how-to/index.html#check-a-street-or-intersection` (the guide's crash-map
    walkthrough) when the guide has that heading, else the guide's top as
    before. Every other page's bar is unchanged.
  - The city page's "Risky intersections" section links
    `how-to/index.html#find-intersections-to-investigate` ("Guide: finding
    intersections to investigate"), under the methods link, when the guide has
    that heading; like the other sections' guide links (#109).
  - The crash map's filters explain unknown ages and the partial latest year
    where they are, not only in the guide: a "?" button beside **Cyclists**
    (term `age`) and one beside **To year** (term `years`), in the same pattern
    as the four existing ones (button outside the label, `TIPS` entry, tooltip
    and aria-label filled at the page's end).
    - `age`: a crash with no cyclist age counts under all ages only; the newest
      reports often lack the age, so the latest year's child counts run low;
      then "N of the M crashes on this map have no age recorded" (rows with
      neither `child` nor `adult`, which is exactly the UNKNOWN_AGE group).
    - `years`: "The crashes on record run to <Mon YYYY>." (the latest crash by
      year and month, parsed from `ym`, which `movement.crash_rows` writes as
      `%b %Y`), then the static sentence that the latest year is partial.
    - The runtime parts are added to the static `TIPS` strings after `DATA` is
      read, so `test_map_terms` still finds each definition as a literal.
  - `site/how-to.md` step 2 gains one sentence pointing at the "?" buttons.
- Changed areas and affected producers and consumers:
  - `src/bike_safety_ca/report/movement_map.html`: filter markup and TIPS.
    The site copies each city's crash map from `output/`, so these two buttons
    reach the site only when the cities' maps are rebuilt; the bar link and the
    city page link take effect at the next site build.
  - `src/bike_safety_ca/site/build.py`: `_in_guide` (split out of `_guide`),
    `CRASH_GUIDE`, `_links(..., section=)`, `add_bar(..., section=)`, the
    crash map's `add_bar` call, the risky intersections section.
  - Tests: `tests/test_site.py::test_a_city_page_links_the_guide_sections_it_has`
    (new section, risky-section placement, crash map bar with and without the
    heading); `tests/test_movement_page.py` (button inventory now six;
    new `test_the_age_and_year_filters_say_what_the_records_leave_out`, made-up
    rows given out of date order).
- Pattern inventory: the city page's guide links are hospital, crashes, risky
  intersections (new) and routes (schools only); all go through `_guide`. The
  only map page given a section is the crash map; route maps keep the guide's
  top (their guide is walkbike's maps guide, linked separately).
- Verification:
  - `make check` | staged tree | lint, mypy clean, 1020 passed | slow deselected | bsc-implementer-2
  - Real-data site build from this tree into a scratch folder (outside the
    repository): all four cities' pages carry the risky-intersections guide
    link and their crash maps' bars open the guide at the crash-map section.
  - A crash map rendered from made-up rows with this template, headless Chrome
    at 1280: both "?" buttons sit beside their fields on the first row.
- Settled decisions (do not re-report):
  - The crash map's guide link is the bar's existing "How to use" link aimed at
    the section, not a new link inside the map's own controls: the template is
    also used outside the site, where there is no guide.
  - "The latest year is partial" is stated whenever the map has data, not only
    when its last month is before December: reports keep arriving for months
    after a crash (docs: site/methods/crashes.md, "The latest year is partial").
  - Retaking the guide's screenshots (the third "Left" item of #86) is not in
    this change.
- Known limitations and out of scope: the cities' crash maps in `output/` are
  not rebuilt by this change.

## Review, round 1 of 3

Loop `guide-links-3-1`. **Round 1 verdict — Accepted.**

No findings. The crash map's bar points to the rendered walkthrough heading when present and falls back to the guide's opening page. The risky-intersections section links to its walkthrough when available.

All 274 tests in `tests/test_site.py`, `tests/test_movement_page.py` and `tests/test_map_terms.py` passed from the snapshot. At 320 px and 1280 px in headless Chrome, both new buttons fit beside their fields and showed their definitions on focus and click. The accessible labels included the same text. The synthetic map reported one unknown-age crash out of three and a December cutoff from out-of-order rows. The definitions will appear in the published maps when the city maps are rebuilt.
