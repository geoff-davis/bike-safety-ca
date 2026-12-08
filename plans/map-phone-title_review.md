# Review: map-phone-title

## Current state

- Status: accepted (round 1)
- Next action: commit, pull request, merge on the user's word
- Base commit: `1328928`; snapshot: `/tmp/bsc-review/map-phone-title-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-phone-title-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `../bike-safety-ca-map-render`
- Reviewer: `bsc-reviewer` (Codex), lock `/tmp/bsc-review/reviewer.lock`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T07:04:55Z`

## Handoff, round 1

- Tier: Small
- Purpose: redesign spec v2, section 14. On the site, a phone's 52 px
  bar (#167, `MAP_HEADER_STYLE` in `site/build.py`) names the map
  and the city. Below 480 px the crash map's own `h1#title` now
  leaves the screen when that bar is there
  (`#site-bar~header #title`: `add_bar` puts the bar straight after
  `<body>`, before the map's `header`). It is hidden visually, not
  with `display:none`, as bsc-implementer-2 suggested, so the page
  keeps an h1 for screen readers. A map opened without the bar keeps
  its heading. The print title (`#ptitleh`) is separate and unchanged.
- Test: the rule sits in the 480 px block, and the template mentions
  `#site-bar` only there. `make check` passed (1156).
- Headless Chrome, Los Altos render with `add_bar` and
  `dress_crash_map` applied, at 320, 390, 480 and 600 px: below 480
  the bar's title stands alone and the view buttons follow it; at 600
  the map's heading shows as before.
- Not in this change: at about 600 px the three full-length view
  buttons wrap (an existing tablet-width layout).

## Review verdict, map-phone-title-1 round 1

- Verdict: **accepted**, round 1. No correctness findings.
- Verification: rendered a synthetic map with vendored Leaflet in Chrome, both standalone and after running the staged `add_bar` and `dress_crash_map` helpers. On the published map at 320, 390 and 480 px, the 52 px site bar supplied the visible title and the clipped map heading remained the single level-one heading in the accessibility tree. At 481, 600 and 1,000 px the map heading was visible. On the standalone map it remained visible at all six widths. A PDF generated from the published map retained the separate print title. The implementer reports 1,156 tests passed in `make check`.
