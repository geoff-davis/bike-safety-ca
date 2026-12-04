# Review: map-spacing

## Current state

- Status: complete (accepted, round 1)
- Next action: commit and push when the user asks
- Base commit: `15211e4`; snapshot: `/tmp/bsc-review/map-spacing-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-spacing-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-unusual`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-04T01:59:07Z`

## Handoff, round 1

- Tier: Light
- Intended behavior and acceptance criteria:
  - `report/movement_map.html`, `layout()`: at the intersection zoom,
    crashes at a corner whose crash points fall in the same 10-pixel cell
    fan out round that point. The distance of the m-th (m from 2) was
    `10+3*m` pixels, so five repeats sat 16 to 25 pixels apart and their
    diagrams (about 45 pixels long) ran together. It is now
    `22*Math.sqrt(m)` at the same turning angle (2.4 radians a step), the
    sunflower spacing, which keeps neighbours about a diagram's width
    apart however many there are. The first crash stays at its crash point.
    Nothing else in the layout changes: crashes with no direction, crashes
    whose movements do not meet and mid-block crashes keep their own rules.
  - `scripts/guide_screenshots.py`: the guide's picture of the diagrams is
    now a close-up (the map's controls and side panel hidden, a window
    narrower than the guide's column).
  - `site/how-to.md`, `site/methods/risky-intersections.md`,
    `docs/forecasting_model.md` (exempt): the idea before the detail.
- Changed areas and affected producers and consumers:
  - Every crash map built after this draws repeats further apart when
    zoomed in to a corner, on screen and in the corner prints. Maps already
    built are unchanged until rebuilt.
- Pattern inventory (class-level fixes): not a class-level fix.
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` | staged tree on `15211e4` | 792 passed, coverage 93% | slow tests deselected | implementer |
  | `uv run --locked python scripts/guide_screenshots.py` | same | seven pictures; the demo corner's five repeated right hooks can be told apart | none | implementer |
  | the same rule tried on a built map's busiest corner (43 crashes), before and after | same | a wider cluster, still inside the intersection, single crashes easier to tell apart | looked at by the implementer only | implementer |

- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | First crash at a point is not moved (m = 1) | read of the expression | survived | `sp` is 0 for m = 1, as before |
  | Offsets are whole pixels | read of the expression | survived | `Math.round` is applied to the sum, as before |
  | Positions of repeats | not exercised by tests | | the page's browser tests do not pin the distance |

- Settled decisions (do not re-report):
  - The pictures are of the demo city (made-up crashes).
  - The wording of the guide, the methods page and the write-up is the
    user's to settle.
- Known limitations and out of scope:
  - A corner with dozens of crashes is still crowded; the rule spreads it
    more evenly and does not thin it.
  - `docs/demo/crash_movement_map.html` is a built copy of the demo map
    and is not rebuilt here.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Reviewer verdict, round 1

- Verdict: **accepted, round 1**.
- Findings: none. The repeated-corner branch changes only its radial spacing; grouping, angle, integer rounding, first-crash placement and the separate missing-direction/nonmeeting/mid-block branches are preserved. The screenshot close-up hides the controls and panel, invalidates map size and retains the synthetic-data banner.
- Validation: snapshot `tests/test_movement_page.py`: **22 passed**. Independently ran the actual layout function in Node with 43 repeated synthetic crashes, verifying zero offset for the first and the new rounded offsets for the rest. Inspected the staged close-up image: synthetic labeling is visible and the repeated diagrams are distinguishable.
- Review confined to `/tmp/bsc-review/map-spacing-r1/` and this handoff, with synthetic probes only. No real records or external generated outputs inspected; the real busy-corner check remains the implementer's reported verification. Exempt wording remains the user's decision.
- Acceptance does not authorize a commit, push, merge or deployment.
