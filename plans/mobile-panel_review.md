# Review: mobile-panel

## Current state

- Status: complete (accepted, round 1)
- Next action: commit and push when the user asks
- Base commit: `334e2bb`; snapshot: `/tmp/bsc-review/mobile-panel-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `mobile-panel-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-mobile-panel`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-04T03:53:37Z`

## Handoff, round 1

- Tier: Light
- Intended behavior and acceptance criteria:
  - The user reported that on a phone the crash map's lists (risky
    intersections, corners with unusually many crashes) cannot be reached
    by scrolling. Cause, in `report/movement_map.html`: `html,body` are
    100% tall and `main` is a flex item with `min-height:0`; at 760 px or
    narrower the map asked for at least 60vh and the panel (`overflow:auto`,
    so it can shrink to nothing) got what was left of the screen under the
    controls, which on a phone is little or none. The page itself did not
    scroll.
  - Now, at 760 px or narrower, the page scrolls as a whole: `html,body`
    take their content's height, `body` and `main` are blocks, the map is
    60svh tall (60vh where `svh` is unknown; at least 300 px), and the
    panel follows at its full length with no scrolling of its own.
  - A panel row that leads to a place on the map (an intersection in
    view, a ranked corner, a corner with unusually many crashes) calls
    `toMap()`, which scrolls the map back to the top of the screen only if
    it has been scrolled out above. On a wide screen the map is never
    above the screen, so nothing moves.
  - The map's key starts closed on a narrow screen as it does on a short
    one.
  - Wider than 760 px, nothing changes.
- Changed areas and affected producers and consumers:
  - Every crash map built after this; maps already built are unchanged
    until rebuilt. Print rules (`@media print`, `body.printing`) are not
    touched; they already make the page and the panel full length.
- Pattern inventory (class-level fixes): the site's other pages scroll
  normally; the route maps come from another repository.
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` | staged tree on `334e2bb` | 797 passed, coverage 93% | slow tests deselected | implementer |
  | demo map in headless Chrome, window 500 px wide (its narrowest), measured in the page | base | page as tall as the window (no scroll); panel 38 px tall under the map | none | implementer |
  | the same, with this change, in each of the three views | staged tree | page 2,200 to 3,600 px tall; panel at full length under the map; a click on a list row with the page scrolled to the bottom brings the map's top to 0 and opens the pop-up | none | implementer |
  | the same at 1100 px wide | staged tree | page as tall as the window, map and panel side by side, no scroll on a row click | none | implementer |

- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Narrow: page scrolls, panel full length | headless Chrome probe | survived | CSS; not in the test suite, which has no browser |
  | Wide: layout unchanged | headless Chrome probe | survived | |
  | Row click with the map in sight: no scroll; scrolled away above: brought back | `test_the_corners_with_unusually_many_crashes_have_a_view_of_their_own` | caught | the unusual list's rows; the other two handlers call the same `toMap` |
  | A browser with no `scrollIntoView` | read of `toMap` | survived | guarded |
  | Key closed on a narrow or a short screen, open on a tall wide one | `test_the_key_starts_closed_where_it_would_cover_the_map` | caught | the stand-in browser now has an `innerWidth` (1200) |
  | Touch: dragging on the map pans the map, not the page | not exercised | | the map is 60% of the screen's height, so there is always page above or below it to drag |

- Settled decisions (do not re-report):
  - The 760 px breakpoint is unchanged.
- Known limitations and out of scope:
  - Not tried on a real phone; the user will.
  - The header's controls take several rows on a phone; not changed here.
  - The site's four cities need their maps rebuilt before the fix shows.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Reviewer verdict, round 1

- Verdict: **accepted, round 1**.
- Findings: none. Reviewed the narrow-screen block layout and viewport-height fallback, removal of the panel's independent scrolling, guarded scroll-back calls in all three location-row handlers, and narrow/short-screen legend default. Wide-screen and print declarations remain compatible.
- Validation: snapshot `tests/test_movement_page.py`: **27 passed**. Independently ran real Chrome on synthetic markup using the snapshot's actual CSS and `toMap` handler. At 500px the page grew to 4,336px, the panel had its full 3,709px height, and scroll-back moved the map top from -3,423px to 0. At 1100px the page stayed viewport-height, map/panel were side by side and scroll-back left the map position unchanged.
- Review confined to `/tmp/bsc-review/mobile-panel-r1/` and this handoff, with temporary synthetic browser inputs only; no real records or external generated outputs inspected. A real-phone touch check remains outstanding as stated in the handoff.
- Acceptance does not authorize a commit, push, merge or deployment.
