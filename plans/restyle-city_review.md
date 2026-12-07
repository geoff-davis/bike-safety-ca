# Review: restyle-city

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `669e9c5`; snapshot: `/tmp/bsc-review/restyle-city-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `restyle-city-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `../bike-safety-ca-restyle-city`
- Reviewer: `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Started `2026-12-07T17:58:46Z`; expires (UTC) `2026-12-07T18:58:46Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior: step 3 of the redesign spec v2: section 4 (city page) and
  8.4 (a reason every priority shares is said once).
  - Title block unchanged; then up to three bordered cards (crashes recorded,
    involving a young cyclist, corners with unusually many crashes; a card is left
    out when its figure is missing) and one muted caveat line, which also carries
    the map-count sentence (`_on_map`) when there is one.
  - On-page links between two rules, only to sections that exist (routes left out
    with no study).
  - Crash map: the reporting warning under the heading (rewording is issue #148,
    out of scope), then the preview (itself the link) beside a description, a
    primary button "Open the crash map" and a muted stack of links. With no
    picture, the button alone.
  - Risky intersections: a table Rank, Corner, Recorded, Expected (the Expected
    column is left out when no corner has an estimate), parsed from the model's
    note as `_brief` did (`_counted`); links in one muted row; the reasons table
    still folded in "The top N, and why"; the method caveat below at 14px.
  - Unusual corners: a table Rank, Corner, Recorded, Typical, Chance alone?,
    Pattern on the crash map (column only when the map holds patterns; "None
    repeated" for a corner with none). New `ranking.typical` and
    `ranking.chance`; `stands_out` uses `typical` (same text).
  - Routes: one card per study (preview, title with a Draft badge, description,
    "Open the route map" button, folded per-destination list; priorities by mode
    in two `<details open>` columns, reasons on a muted line; sources folded
    with their count). With no study, a slim box: not yet studied, how many
    cities have a study, links to same-county cities that do, and the methods link.
  - Hospital: a tinted callout with two quiet buttons (county only when it has a
    report). Printable maps in two columns. Credits unchanged.
  - Removed as unused: `_brief`, `_guide` (bare `_guide_link` replaces it),
    `PREVIEW`, `ol.corners`.
- Changed: `site/build.py`, `site/style.css`, `report/ranking.py`,
  `tests/test_site.py` (city page assertions moved to the new markup; a test of
  8.4).
- Verification: `make check` | staged | 1099 passed | bsc-implementer-2. Real site
  built and looked at in Chrome at 1280px and 390px.
- Settled decisions: section icons stay on headings and page links (the mock
  omits them; the site has them by an earlier decision); the site's wording wins
  over the mock's ("Bike injuries treated in hospital" in the page links);
  phone-specific layout is spec section 14, a later step; the reporting notice's
  wording and placement are issue #148.

## Review, round 1

**Verdict — changes required (restyle-city-1, round 1 of 3).**

- **RC-001 (confirmed regression).** `src/bike_safety_ca/site/build.py:1064–1068` describes every available risk estimate as “per 10 years.” A synthetic site built with a ranking that has no year metadata shows “about 2.5” in the Expected column. That is the unscaled estimate over the years used, as the caveat correctly says, and the headline gives it the wrong unit. Use the same ranking period and unit for the introduction and the values.
- **RC-002 (confirmed).** `src/bike_safety_ca/site/build.py:985–988` omits known zeros alongside missing figures. I built with an explicit young-cyclist column totaling zero and an eligible ranking where no corner cleared the unusual cutoff. The page showed the overall count and the unusual section correctly said no corner stood out, but neither available zero appeared in the cards. The handoff calls for omitting a card when its figure is missing. Check whether the young-cyclist column or the unusual series is available independently of its count.
- **RC-003 (confirmed regression).** `src/bike_safety_ca/site/build.py:579–594` uses “None repeated” when the row has no matching entry in the crash map. In a synthetic build the map lists Oak with a pattern, and the newer ranking lists Oak and Elm. The Elm row says “None repeated” even though Elm is absent from the map's unusual view. Distinguish an available map entry with no repeated pattern from a missing entry.
- **RC-004 (confirmed regression).** `src/bike_safety_ca/site/style.css:145–155` gives the priority grid an 18rem minimum even when its study card has less space and clips overflow. In Chromium at 320 CSS px the reason “Long crossing with no marked crosswalk near a school” extended 37px beyond the clipping edge. Let the single grid column shrink to fit so all priority text can be read under the current layout.

All 90 site tests and 15 ranking tests passed with warnings treated as errors. The data cases used a full synthetic site build, and the narrow layout case was measured in offline Chromium.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/restyle-city-r2/`
- RC-001: the risky intersections' intro takes its unit from the ranking, `ranking.unit(ranked_years(city))` ("per 10 years", or "over the years used" when the years are not recorded), the unit `why` gives the Expected values in. Test: the undated fixture says "over the years used"; the dated one "per 10 years".
- RC-002: the young-cyclist card shows whenever the summary has the column (`child_label`), zero included; the unusual card whenever the ranking has the list (`unusual(city) is not None`), zero included. Tests: a zero column, no column, and a list with no corner.
- RC-003: new `_map_unusual` (the parse `map_shared` did, shared) and `map_holds` (the corners the map holds, by number and streets). A row the map does not hold says "Not on the crash map"; "None repeated" only for a corner it holds with nothing shared. Test: the existing cases now exact per case, plus a map that holds Elm (nothing shared) and another corner with a pattern.
- RC-004: the cards' and priorities' grids use `minmax(min(14rem, 100%), 1fr)` and `minmax(min(18rem, 100%), 1fr)`, so a single column shrinks to the card. Test on the stylesheet.
- Verification: `make check` | staged | passed | bsc-implementer-2.

## Review, round 2

**Verdict — changes required (restyle-city-1, round 2 of 3).**

- **RC-003 (confirmed, partially resolved).** The original absent-corner case now reports absence, and a matching corner with no pattern says “None repeated.” `src/bike_safety_ca/site/build.py:414–423,598–602` still treats a changed rank number as proof that the corner is absent. I built a map and city page with the same two corners, each at exactly the same name and coordinates in both inputs, and reversed their order on the map. Both city rows said “Not on the crash map” even though both appear in the map's unusual view. Keep the strict pattern match if needed, but describe an unmatched pattern as unavailable unless the corner's absence is established independently of its rank.
- **RC-001, RC-002 and RC-004 resolved.** The undated ranking uses “over the years used,” both known zero cards display, and the original priority reason fits without clipping at 320 CSS px in Chromium.

All 106 site and ranking tests passed with warnings treated as errors. I reran the data cases on full synthetic builds and the narrow layout in offline Chromium.

## Handoff, round 3

- Snapshot: `/tmp/bsc-review/restyle-city-r3/`
- RC-003: a row with no map entry under its number and streets now says "Not available", not "Not on the crash map": the map may hold the corner under another number. "None repeated" stays for a corner matched with nothing shared; the strict match for patterns is kept. `map_holds` says so in its docstring. Test: the changed-number and changed-streets cases expect "Not available", and the page never says "Not on the crash map".
- Verification: `make check` | staged | passed | bsc-implementer-2.

## Review, round 3

**Verdict — accepted (restyle-city-1, round 3 of 3).**

- **RC-003 resolved.** I rebuilt the synthetic site with Oak and Elm at the same names and coordinates in both inputs and their order reversed on the map. Both pattern cells now say “Not available.” With the order aligned, Oak's verified pattern is shown and Elm's matching entry without a pattern says “None repeated.” With Elm absent, its pattern also reads “Not available.”
- **RC-001, RC-002 and RC-004 remain resolved.** No blocking findings remain.

All 106 site and ranking tests passed with warnings treated as errors.

## Loop restyle-city-2

- Round 1 of at most 3; implementer `bsc-implementer-2` (pane `wF:p4`); reviewer `bsc-reviewer`; started `2026-12-07T18:26:11Z`, expires `2026-12-07T19:26:11Z`.
- Base: `ad516f8` (PR #149's head, main merged in); snapshot `/tmp/bsc-review/restyle-city2-r1/`.
- Change: the user saw the hospital box's buttons sit above its heading. The h2 kept its usual top margin while the buttons had less. Now the box has even 1.75rem padding, its h2 has no top margin, the buttons' column has no margin, and the text column's last child has no bottom margin. CSS only, plus a stylesheet test.
- Verification: `make check` | staged | passed | bsc-implementer-2; looked at in Chrome at 1280px.

## Review, restyle-city-2 round 1

**Verdict — accepted (restyle-city-2, round 1 of 3).**

In Chromium at 1280 CSS px, the hospital heading and first button started at the same height, 28px from the callout's top. This held both with and without a county report. At 320 CSS px, the buttons stacked below the text and stayed within the callout. The links and the `#hospital` jump worked on the synthetic build.

All 92 site tests passed with warnings treated as errors. No blocking findings remain.
