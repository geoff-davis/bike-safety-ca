# Review: street names in the Streets view

- Loop: street-names-1. Reviewer: bsc-reviewer. Implementer: bsc-implementer (pane wF:p9). At most 3 rounds, 60 minutes from 2026-12-26T20:05Z.
- Base commit: 7109c9c. Snapshot, round 1: /tmp/bsc-review/street-names-r1 (staged.diff, tree/).
- Tree: f09ccf55e778f0130c603c27317585b2616c9f68

## What it is meant to do

In the crash map's Streets view, a listed street's name was drawn over the background map's own street labels, so both were unreadable. Now no two texts share a place:

- After the listed streets' names and numbers are placed, any other street's label or crash count that one of them would cover is taken off (`stHid`); it comes back when the names are next placed.
- Labels are compared as turned boxes (`stText`, `stCovers`), not by the upright box around them.
- A street found by the search keeps its name: the listed names go elsewhere (`found`).
- After a jump (`viewreset`) Leaflet moves its marks only once `moveend` is over, so the names are placed again.

Placement among the listed streets is unchanged: the first in the list is placed first. Nothing changes in the other views, the lists, the shading or the pop-ups.

## Checks

- `make check`: 2,905 passed, 1 skipped. The new test fails without the change.
- Chrome, totals over 156 Oakland views (biking and walking; 360, 390, 1280 px; 26 views each, zoom 11 to 16): covered map labels 86 before, 0 after. San Francisco 51, Berkeley 35 and Los Altos 2 on the live site (78 views each), 0 after.
- Zooming by the buttons, dragging, choosing a street, searching for one, switching view and back, print layout, and a shared link to a corner at 390 px: no overlap, nothing left hidden in another view, no page error.

## Settled

- A covered crash count is hidden, not moved: its pop-up still gives it.
- Covered labels give way to listed streets, as the coordinator asked for the top-ranked streets to win.

## Verdict, street-names-1, round 1

- Tree: f09ccf55e778f0130c603c27317585b2616c9f68
- No blocking findings. I checked the placement of names and number-only markers around search results, restoration of hidden labels and counts, and the redraw after a view reset. A Node check of the snapshot's geometry across 58,497 positions and angles missed no sampled overlaps. The staged diff also passes the reverse application check.
- I relied on the handoff for browser checks and the full test suite.
- Verdict: accepted

## Outcome

Accepted in round 1. Measured again on the final code: 0 covered labels and 0 covered counts over the same 156 Oakland views.
