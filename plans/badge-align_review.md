# Review: badge-align

## Current state

- Status: complete (accepted, round 1)
- Next action: commit when the user asks
- Base commit: `e9253be`; snapshot: `/tmp/bsc-review/badge-align-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `badge-align-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-badge-align`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-03T19:43:41Z` (sent `2026-12-03T18:43:41Z`)

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria: on the home page, each city's
  links (`a.badge`: crash map, risky intersections, walking and cycling
  routes) show their picture and words centred in the pill. The user
  reported them sitting to the right and high after the pictures were
  added in pull request 66.
- Cause, measured in Chrome: the picture was placed against the text's
  baseline (`vertical-align: -.17em`), which left 2.0 px above it and
  4.3 px below in a 19.3 px pill. The pill's padding was equal on both
  sides, but a picture has empty space of its own around its lines, so the
  content looked pushed right.
- The change (`src/bike_safety_ca/site/style.css` only): `a.badge`
  becomes `inline-flex` with `align-items: center`, `line-height: 1`
  and its own padding (smaller on the left), and sits at
  `vertical-align: middle` beside the city's name. The picture inside it
  loses its margin and baseline offset; the gap between picture and words
  is the flex `gap`.
- Changed areas and affected consumers: `a.badge` is used only by the
  home page's city links. `svg.ic` elsewhere (headings, jump buttons,
  hospital links) is unchanged.
- Verification (run by bsc-implementer): `make check` passed (count in
  the commit message); the links were rendered before and after at four
  times magnification and compared by eye.
- Settled decisions (do not re-report): the pill is about 1 px taller than
  before. The city page's jump buttons are left as they are; the user
  reported only the home page's links.
- Known limitations and out of scope: checked in Chrome on Linux only; the
  user's browser and fonts may differ, which is why the centring is now
  done by the box and not by font metrics.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Reviewer verdict, round 1

- Verdict: **accepted, round 1**.
- Findings: none. The more-specific `a.badge` rule overrides the earlier inline-block display and padding, centers the SVG and anonymous text flex item, and replaces the SVG's baseline spacing with a flex gap. The `a.badge svg.ic` override is scoped to the home-page city badges; headings, action buttons and hospital icons retain their existing rules, and badge hover color remains intact.
- Validation: inspected the full CSS cascade and confirmed badge markup usage in the snapshot. No new tests or browser render performed for this CSS-only adjustment; the before/after Chrome check remains the implementer's reported verification.
- Review confined to `/tmp/bsc-review/badge-align-r1/` and this handoff; no real records or generated site outputs inspected.
- Acceptance does not authorize a commit, push, merge or deployment.
