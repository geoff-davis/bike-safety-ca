# Review: restyle-phone (redesign spec v2, section 14, pages)

## Loop

- Loop `restyle-phone-1`, round 1 of at most 3; implementer `bsc-implementer-2` (pane `wF:p4`), worktree `../bike-safety-ca-restyle-phone`; reviewer `bsc-reviewer`; started `2026-12-07T21:50:21Z`, expires `2026-12-07T22:50:21Z`.
- Base `476b0b8`; snapshot `/tmp/bsc-review/restyle-phone-r1/`.

## Handoff, round 1

- Intended behavior, at 480px and narrower (the maps' phone layouts are bsc-implementer's, not here):
  - Header about 56px: the wordmark and a Menu button (`details.menu`, from `_menu`, after the row of links in both `_bar` and the report page's header) that holds the site's links; the row of links is hidden. Wider, the menu is hidden. Side padding 20px, h1 32px, lead 17px.
  - Home index: each city row a two-line grid, name, crashes and years first, then its three map cells; table head visually hidden (kept for screen readers); no sideways scroll.
  - City page: the count cards as one bordered list; `nav.actions` a row of chips that scrolls sideways; each corners table (`table.corners`, both the risky and the unusual) a stack per row, the rank to the left, the corner, then "Recorded 3 · Expected about 3.6" from `data-label` attributes that `_labelled` adds to every cell from the column headings; `a.button` full width at 48px; the yearly chart scales to the column.
- Changed: `site/build.py`, `site/style.css`, `tests/test_site.py` (expected corner rows now carry `data-label`; `aria-current` counted twice, bar and menu; a new test for the menu and the labeller).
- Verification: `make check` | staged | passed (exit 0) | bsc-implementer-2; looked at in Chrome at 390px on the real site.

## Review, round 1

**Verdict — changes required (restyle-phone-1, round 1 of 3).**

- **RP-001 (confirmed).** `src/bike_safety_ca/site/style.css:295–306` lets the home grid's intrinsic tracks widen the page, outside the table wrapper. In Chromium at a 320px viewport with a normal vertical scrollbar, the document has 305px available but scrolls to 313px. The default synthetic city rows push the year and last map column to x=312.5. Let the tracks and their labels fit within the available width so the home page needs no sideways scroll.
- **RP-002 (confirmed keyboard regression).** The open overlay (`src/bike_safety_ca/site/style.css:288–290`) stays over the page when Tab leaves the last menu link. At 390px in Chromium, Tab from Source code focused “How to use this site” in the home hero, but the menu still covered that link and its focus indicator. Close the overlay when focus leaves it, or use a layout that keeps the next focus target visible.
- **RP-003 (confirmed).** The later 640px screen rule (`src/bike_safety_ca/site/build.py:2135–2137`) overrides the hospital phone gutters and headline size. At 390px Chromium computed 16px header padding and a 34px h1 instead of 20px and 32px. The open menu starts at y=56 while the header ends at y=68.6 (`build.py:2131`). Apply the smaller-breakpoint overrides after the broader ones and anchor the menu below the actual header.
- **RP-004 (confirmed readability regression).** `src/bike_safety_ca/site/style.css:333` scales the entire yearly chart, including the figures. With a synthetic 21-year series, the SVG labels' rendered bounds dropped from 12px tall on desktop to 4px at 320px and 5px at 390px. The scaled phone chart needs a readable way to see its years and counts.

All 95 site tests passed with warnings treated as errors. I measured the layouts and drove real Tab events in offline Chromium on synthetic pages.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/restyle-phone-r2/`
- RP-001: on a phone `table.index` and its `tbody` are blocks, and each city row is a grid of `auto auto minmax(0,1fr) auto`: the name over the first three columns and the count in the last; the links in the first three, the last link to the end. The years are left off on a phone (the spec's first line is name and bike crashes; the years are on the city's page). Checked in Chrome at 320px with a scrollbar: no sideways scroll, names whole.
- RP-002: `details.menu` closes on `focusout` when focus moves outside it, and on Escape (focus returns to its summary). Inline handlers; the site sets no Content-Security-Policy.
- RP-003: the report page's 480px block now comes after its 640px block, so its 20px gutters and 32px h1 win; the header is `position:relative` and the open menu sits at `top:100%` of it.
- RP-004: the yearly chart is no longer scaled on a phone; it keeps its size and its figure scrolls sideways.
- Verification: `make check` | staged | passed (exit 0) | bsc-implementer-2.

## Review, round 2

**Verdict — changes required (restyle-phone-1, round 2 of 3).**

- **RP-004 (confirmed, still open).** The phone layout restores readable chart labels, but the yearly chart still needs to fit the column as stated in round 1. At a 320px viewport, the synthetic 21-year chart is 916px wide in a 246px figure, with 670px of horizontal scrolling needed to see the most recent years. The full trend should fit in the column, with a readable way to get the year and count values.

RP-001 through RP-003 are resolved. The home page fit at 320, 390 and 480px with a vertical scrollbar, and the full navigation returned at 481px. Tab closed both menus when focus left their last link, keeping the next focus target visible. Escape returned focus to Menu. The hospital header computed 20px gutters and a 32px heading, with the menu anchored to the header.

All 95 site tests passed with warnings treated as errors. Layout and keyboard checks used synthetic pages in Chromium.

RP-004 location `src/bike_safety_ca/site/style.css:344` (the phone rule for `figure.years`).

## Handoff, round 3

- Snapshot: `/tmp/bsc-review/restyle-phone-r3/`
- RP-004: `years_chart` also writes the counts as `ol.years-list`, a bar per line (year, a bar whose width is the count's share of the largest, the count), in the same figure. At 480px and narrower the SVG is hidden and the list shown; wider, the reverse, so only one is in the accessibility tree at a time. The list fits any column (grid `2.6rem minmax(0,1fr) 2.5rem`, 13px figures); the figure takes the note's full row on a phone. Checked in Chrome at 320px and 390px: every year and count readable, nothing clipped, no sideways scroll. Test asserts the list and its widths.
- Verification: `make check` | staged | passed (exit 0) | bsc-implementer-2.

## Review, round 3

**Verdict — accepted (restyle-phone-1, round 3 of 3).**

RP-004 is resolved. In Chromium at 320, 390 and 480px, the synthetic 21-year chart showed the full series with readable 13px year and count labels and no horizontal scrolling. The missing year showed zero and the caption named the partial final year. The accessibility tree showed the list through 480px and the SVG at 481px and 1280px.

- **RP-005 (confirmed, non-blocking).** The global `.n` width of 3rem (`src/bike_safety_ca/site/style.css:73`) is wider than the chart's 2.5rem grid track (lines 242–245). At 320px the count text ends at x=293, 8px past the figure's right edge at x=285. The values remain visible with 12px of space before the viewport edge, and the page has no horizontal overflow.

All 95 site tests passed with warnings treated as errors. The home grid, report heading and menu keyboard behavior also passed the synthetic Chromium checks from round 2.
