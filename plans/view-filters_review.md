# Review: view-filters

## Current state

- Status: complete (accepted, round 2)
- Next action: commit and push when the user asks
- Base commit: `0e84125`; snapshot: `/tmp/bsc-review/view-filters-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `view-filters-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-view-filters`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-04T04:41:05Z`

## Handoff, round 1

- Tier: Light
- Intended behavior and acceptance criteria:
  - The user asked that filters with no bearing on the risk views be
    greyed out and disabled, or hidden. The crash map's seven filters
    (cyclists' age, area, years, school commute hours, other party, wrong
    side, after dark) choose among recorded crashes. The two other views
    under "Show" (risky intersections, corners with unusually many crashes)
    draw and list the model's corners, which no filter changes; a filter
    left in sight there looks as if it did.
  - In `report/movement_map.html` the seven filters are now inside
    `<span id="filters">` (`display:contents`, so the header's layout in
    the recorded-crashes view is as before; `[hidden]` hides it). `draw()`
    sets `hidden` whenever the view is not recorded crashes, so it holds
    however the view was reached (the menu, the address, the pop-up's
    "See this corner's crashes"). The filters keep their values and
    return with the recorded crashes. Hidden was chosen over greyed out:
    on a phone the filters take four rows above the map.
  - The line at the right of the header, which counted the crashes
    matching the filters, says in those views what is listed and that
    the crash filters do not apply.
  - A print of one of those views (`filters()`, also used by `--pdf` for
    `predicted_risk.pdf`) no longer lists the filters; it gives the zoom,
    the background and the date. The key printed with it already gives
    the years the corners come from.
  - `scripts/guide_screenshots.py`: the picture of the controls is taken
    in the recorded-crashes view (the Show menu boxed, as the guide's step
    says to change it from there); and the close-up picture, taken in a
    window narrow enough for the page's narrow layout (since #76), gives
    the map the rest of the window, so that picture is unchanged.
  - `site/how-to.md` and `docs/guide.md` say that the filters are put
    away in those views. Three pictures of the demo city are retaken:
    `show-controls.png`, `risk.png`, `unusual.png`.
- Changed areas and affected producers and consumers:
  - Every crash map built after this, and the PDF of the risk view.
    The site's four cities need a rebuild to show it.
- Pattern inventory (class-level fixes): no other page has filters and a
  view switch.
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` | staged tree on `0e84125` | 798 passed | slow tests deselected | implementer |
  | demo map in headless Chrome at 1100 and 500 px wide, each view | staged tree | recorded crashes: header as before; the two other views: only Show and Print, with the new line | none | implementer |
  | `scripts/guide_screenshots.py`, each picture compared with the committed one | staged tree | `city-page`, `corner`, `two-lists`, `diagrams` identical; `crash-map` differed in 38 pixels (rendering noise; committed file kept); the three named above changed as meant | none | implementer |

- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Filters shown with recorded crashes, hidden in each other view, shown again on return | `test_the_crash_filters_are_put_away_in_the_views_of_the_model_s_corners` | caught | |
  | The header line in each view | same test | caught | |
  | A print of a model view names no filter; a print of recorded crashes still does | same test | caught | the stand-in menus are given their chosen options |
  | Opened on a view by the address | read: `draw()` runs after the view is set | survived | |
  | A map built with no ranking (no Show menu) | existing tests | survived | `shown()` is "crashes"; filters stay |
  | `display:contents` keeps the header's layout | headless Chrome pictures | survived | not in the test suite |

- Settled decisions (do not re-report):
  - Hidden, not greyed out.
  - All seven filters go, the area and the years included: the model's
    corners are the city's, over the ranking's own years.
- Known limitations and out of scope:
  - The filters are not applied to the model views in any way; that
    would be a different feature.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| VF-1 | P2 | yes | `report/movement_map.html`, `draw()` and the framing at opening | fixed, confirmed resolved in round 2 | `head()`; `test_the_crash_filters_are_put_away_in_the_views_of_the_model_s_corners`, `test_the_address_can_open_the_map_on_the_corners_with_unusually_many_crashes`; browser probe below |

## Reviewer verdict, round 1

- Verdict: **changes required, round 1**.
- **VF-1 (P2, confirmed): hiding/showing the filters resizes the desktop map without notifying Leaflet.** Location: `src/bike_safety_ca/report/movement_map.html`, `draw()` around the new `$("filters").hidden` assignment (lines 508–512), and the view-switch/initial-view framing paths. At desktop widths the flex map fills the space below the header; hiding the filters removes header rows and increases the map's actual height. Leaflet 1.9.4 caches `getSize()` until `invalidateSize()` or a window resize. No invalidation occurs on these view changes. In headless Chrome at 1100×800, an independent offline synthetic map reported actual map heights 605 → 668 → 605 when switching crashes → risk → crashes, while Leaflet's cached height stayed 633 throughout. The initial mismatch predates the switch; this change adds the unhandled 63-pixel size change. Rendering bounds, centering and fit calculations consequently use a stale viewport; new space can lack map content, and the address-selected risk view is fitted before its header shrinks. Invalidate after the header has its final filters/count layout, coordinate any initial fit with that size, and cover a real browser transition at a width where the header loses rows. Avoid unconditional invalidation from `draw()` that recursively fires redraw events.
- Validation: all **28 movement-page tests passed**. These tests use a map/DOM stand-in with fixed size and therefore do not exercise this resizing regression. Browser probe used the snapshot's vendored Leaflet and only a temporary made-up crash/ranking; no real records inspected. No other correctness findings.
- Review confined to `/tmp/bsc-review/view-filters-r1/` and this handoff, with temporary synthetic browser-probe files only.

## Handoff, round 2

- Answer to VF-1 (confirmed here too): the header's form and the map's
  size are now set in one place, `head(n, lv)`, which hides or shows the
  filters, writes the line beside them and then calls
  `map.invalidateSize({animate:false})`.
  - `draw()` calls `head` first, before it reads `map.getSize()` or
    clears a layer, so what is "in view" is judged at the map's final
    size. This also covers a header whose line wraps differently from
    one zoom level to the next, which could already change its height.
  - Leaflet fires "moveend" from `invalidateSize` when the size changed,
    and `draw` listens to it. A flag, `sizing`, is set around the call,
    and `draw` returns at once while it is set: the drawing in hand goes
    on with the new size, and there is no second drawing inside it.
  - Opened on a model view by the address (`?view=risk`,
    `?view=unusual`), `head(0, 0)` runs before `fitRanked()` or
    `fitOdd()`, so the map is framed at its final size. (The counts
    passed are not used in those views.)
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` | staged tree, round 2 | 798 passed | slow tests deselected | implementer |
  | each part of the fix removed in turn (`head(0,0)` at opening; the `sizing` return in `draw`; the `invalidateSize` call) | staged tree, round 2 | 1, 3 and 2 movement-page tests fail | none | implementer |
  | demo map in headless Chrome at 1100x800 (plain, `?view=risk`, `?view=unusual`) and 500x844 (`?view=unusual`): the map element's size against `map.getSize()` at opening, after each change of view (risk, unusual, crashes, unusual), after "See this corner's crashes", after a zoom | staged tree, round 2 | equal at every step (700x568 with the filters, 700x609 without; 500x454 on the narrow layout); every listed corner inside the frame at opening on a model view; the panel written once per change of view | none | implementer |

- Condition inventory, added:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | The map measures itself after the header has its new form, on every change of view | filters test (the stand-in records the header at each `invalidateSize`) | caught | |
  | A "moveend" from `invalidateSize` starts no drawing inside the drawing | same test (the stand-in fires it; unguarded, the page recurses without end) | caught | |
  | Framed after the filters are put away, when opened by the address | address test | caught | |
  | Real Leaflet sizes | headless Chrome probe | survived | not in the suite, which has no browser |

- Settled decisions (added): `invalidateSize` runs on every drawing; it
  is a no-op when the size is unchanged.

## Reviewer verdict, round 2

- Verdict: **accepted, round 2**.
- **VF-1 resolved (confirmed):** `head` applies filter visibility and count text before invalidating Leaflet's size; `draw` measures its viewport afterward. The `sizing` guard prevents reentrant drawing from invalidation events. Address-selected model views update the header and size before fitting their corners.
- Validation: **86 passed** across `tests/test_movement_page.py` and `tests/test_movement_diagram.py`. Independent headless Chrome probes with the snapshot's vendored Leaflet and made-up crashes/corners passed all 32 size/visibility checks: desktop plain/risk/unusual openings and phone unusual opening, each followed by all view transitions, zoom, and print/restore. Cached map dimensions matched the actual element at every checkpoint (desktop 599px with filters, 639px without; phone 454px; print layout 526px). No additional correctness findings.
- Review confined to `/tmp/bsc-review/view-filters-r2/` and this handoff, with a temporary synthetic browser fixture only. No real records inspected.
- Review acceptance does not authorize a commit, push, merge or deployment.
