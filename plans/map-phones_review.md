# Review: map-phones

One file per task or PR. The implementer and reviewer take turns appending; neither
rewrites the other's text. Move to `plans/archive/` when the task completes.

## Current state

Updated in place each round.

- Status: complete (accepted in round 2)
- Next action: commit and pull request
- Base commit: `521ccd9` (main at `fcf44c7` merged into the branch); snapshot: `/tmp/bsc-review/map-phones-r2/`
- Open findings: none (MPH-1 to MPH-3 fixed and accepted)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-phones-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-map-phones`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Sent (UTC): `2026-12-04T21:35:02Z`; expires (UTC): `2026-12-04T22:35:02Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria (issue #83), all in
  `src/bike_safety_ca/report/movement_map.html`:
  1. Up to 760 px wide the filters sit behind a "Filters" button (`aria-expanded`,
     closed on opening, "(n set)" when any filter differs from its default); the
     Show control, Print and the count stay visible. The map's credit is one line
     on a phone, with the full credits under the lists.
  2. The years are labelled "From year" and "To year". A reversed, out-of-range or
     empty pair gives the reason in words. "Reset filters" puts every filter back
     and drops a picked pattern.
  3. Every list row (patterns, crashes in view, intersections, both model lists)
     holds a real button, reachable by Tab and worked by Enter and Space. A pop-up
     opened that way takes focus and Escape returns it to the row. After a redraw
     focus stays on the same row, else on the list. Collision diagrams are Tab
     stops, named by street and date; street-name labels are not.
  4. Each definition is its own "?" button outside the label, so a tap on a term
     shows its meaning and no longer changes the filter.
  5. On a phone controls are 44 px high with 16 px fields; the key's toggle, a
     pop-up's close and "See this corner's crashes" have 44 px tap areas.
  6. Listed corners carry their number in both model views; corners almost at one
     place share a label.
  7. The title and heading name the view and the city and follow the Show control.
  8. One link colour; each model view's note once, in the panel; 12 px table
     headings.
  - Everything of #87 (PR #98) still holds, and printing is unchanged apart from
    the numbers on the model views' corners.
- Changed areas: the template, used by `report map` for every city;
  `tests/test_movement_page.py` (20 new cases, each failing on the template
  before); `tests/test_report_ranking.py`. Changed expectations: the unusual view's
  "not a finding" note is asserted absent from the key and once in the panel, and
  `test_report_ranking` expects that sentence capitalised, since only the panel's
  remains.
- Verification:
  - `make check` | staged tree | lint clean, mypy clean, 878 passed | slow tests deselected as usual | bsc-implementer
  - One city's map rebuilt from this tree, in headless Chrome. Map's top edge on
    opening: 398 to 133 px at 320, 354 to 133 at 390, 108 to 116 at 1280. Every
    visible control at 320 and 390 is at least 44 px high, fields 16 px. Page
    width equals the window's at 320 and 390 with the filters closed, open, with
    the year message, after Reset, and in both model views (an earlier draft was
    426 px wide with the filters open: `#filters.open` lacked `min-width:0`).
    Title and heading follow the view. Of the 10 marks nearest the map's edges,
    10 pop-ups stay open and inside the map at 390 and 1280. | bsc-implementer
- Condition inventory: the new tests in `tests/test_movement_page.py`, one or more
  per item above; layout (items 1, 5 and the width) is a template check plus the
  Chrome measurements, since Node lays nothing out.
- Settled decisions (do not re-report):
  - Circles and dots are not Tab stops (Leaflet draws them as SVG paths); the lists
    are the keyboard's way to them.
  - The address does not yet follow the view or filters, and there is no search:
    #85 and #84, the next change.
- Known limitations: at 1280 the map starts 8 px lower (Reset takes a third row);
  the desktop credit still overlaps the scale bar; at 320 the Show menu's text is
  cut; headless Chrome only, no screen reader or real phone.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Review, round 1 of 3

Loop `map-phones-1`. Verdict for round 1 **Changes required**.

| ID | Severity | Blocking | Location | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| MPH-1 | Medium | Yes | `src/bike_safety_ca/report/movement_map.html:403`, `:484`, `:491` | Confirmed | The popup initially takes focus when opened with Enter, and Escape works before a resize. After narrowing the desktop window from 1280px to 780px with the corner still visible, the replacement popup had no Escape handler and focus had fallen to the body. Escape then left the popup open. After a vertical resize took the original corner out of view, the popup correctly closed but focus again fell to the body instead of the list. I reproduced both with native Chrome key events and vendored Leaflet. |
| MPH-2 | Medium | Yes | `src/bike_safety_ca/report/movement_map.html:526`, `:589` | Confirmed | The year fields have `min` and `max` bounds, but the spoken and visible validation only covers ranges entirely outside those bounds. With records from 2020 to 2024, Chrome treated the From field in `2019–2024` and the To field in `2020–2025` as invalid. The page set `aria-invalid=false` on both fields, displayed a normal count and gave no reason. The stated behavior calls for explaining out-of-range years. |
| MPH-3 | Low | Yes | `src/bike_safety_ca/report/movement_map.html:31` | Confirmed | The 12px rule for the Streets in view table headings applies to print as well as screen. In Chrome print mode, the same synthetic table’s headings changed from 11.5px to 12px, and its heading row grew by about 1.9px. The stated print exception covers the model corner numbers. |

I used synthetic rows for the browser checks. The print comparison used the staged and pre-change styles from the snapshot.

## Handoff, round 2

Implementer: `bsc-implementer`, pane `wF:p1`. Snapshot: `/tmp/bsc-review/map-phones-r2/`.

All three reproduced in Chrome before fixing, and fixed.

- MPH-1. A pop-up opened from a list by keyboard carries its row's key. Placed
  afresh after a change of size, it gets Escape back, and the focus if it had it.
  If it closes because its corner left the map, focus goes to its row if the row
  is still there, else to the list. Closing by the pop-up's cross also left focus
  on the body, in all four lists; it now returns to the row. Three tests (a
  resize, a pop-up opened by pointer, a resize that closes it). Measured on a
  rebuilt city map: at 390 wide with the map narrowed, focus stays inside the
  pop-up; at 1280 narrowed to 780, where the row's corner leaves the map, the
  pop-up closes and focus is on the list.
- MPH-2. Each year field is checked as the browser checks it (empty, not a number,
  not whole, before the first year, after the last) and the pair for being
  reversed; the reason is given in words and `aria-invalid` set on the field at
  fault. Years at fault now show no crashes rather than a count. One test of
  eight cases; three messages expected by the earlier test are reworded to match.
  Measured: a From year before the records and a To year after them each mark
  their own field, as Chrome's own validity does; an empty field is marked too.
- MPH-3. The headings are 11.5 px again in print and in the print layout, 12 px
  on screen. A template check; the printed heading row measures 47.6 px as
  before (49.5 in round 1).
- Verification: `make check` on the staged tree: lint clean, mypy clean, 888
  passed. Each new test fails on round 1's template.

## Review, round 2 of 3

Loop `map-phones-1`. Verdict for round 2 **Accepted**.

- **MPH-1 resolved.** In Chrome, a popup opened with Enter kept focus after a 1280px-to-780px resize. Escape closed it and focused its row. Shortening the window so the corner left the map closed the popup and focused the list. Activating the popup’s close button with Enter also returned focus to the row.
- **MPH-2 resolved.** With synthetic records for 2020–2024, `2019–2024` and `2020–2025` each marked the correct field invalid, displayed the reason and showed no crash rows. Empty, fractional and reversed years also gave the expected field indicators and messages. A valid range restored the results.
- **MPH-3 resolved.** Chrome reported 12px headings in the Streets in view table on screen and 11.5px both in the intermediate print layout and in print media.

These checks used the staged template, synthetic data and vendored Leaflet.
