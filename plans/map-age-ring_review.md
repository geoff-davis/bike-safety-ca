# Review: map-age-ring

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `4f9b27f`; snapshot: `/tmp/bsc-review/map-age-ring-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-age-ring-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `../bike-safety-ca-map-render`
- Reviewer: `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T04:41:11Z`

## Handoff, round 1

- Tier: Light
- Purpose: redesign spec v2, 8.2. At level 0 (zoom 14 and out) an
  intersection's crashes are one filled circle, so the child outline a
  crash's own dot carries was lost. A ring in `--child`, radius
  `radius(n)+2.5`, weight 2, no fill, not interactive, is drawn just
  outside the circle when any of its crashes (after the filters) had a
  cyclist 18 or under; faded with the circle when a picked pattern dims
  it. Level 1 is unchanged: each crash has its own outlined dot there.
  The level-0 key gains a ring entry; the dot entry now says "(a crash
  away from an intersection)".
- Tests: two (a ring at the corner with a young cyclist, none at
  zoom 15, the key entries; no ring without one). `make check` passed.
- Headless Chrome, Los Altos at zoom 14: the rings draw outside the
  circles. Most Los Altos circles carry one (many young cyclists), so
  the map is busier; the spec asks for it, and the user will be told.

## Review verdict, map-age-ring-1 round 1

- Verdict: **accepted**, round 1. No correctness findings.
- Verification: rendered five made-up crashes across three made-up intersections and one mid-block location in headless Chrome with vendored Leaflet. At zoom 14, only the two qualifying intersections received exterior rings. The radius, stroke, lack of fill and pointer handling matched the handoff, and the underlying corner still opened its popup. Picking a pattern faded the ring with its circle. The adult filter dropped the ring where the young cyclist's crash was excluded and kept the ring on the crash that included both a young and an adult cyclist. Zoom 15 kept the individual outlines and zoom 18 omitted the new rings. Checked the zoom-14 key on screen and in the generated PDF. The implementer reports that `make check` passed.
