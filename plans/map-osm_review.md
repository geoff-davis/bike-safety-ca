# Review: map-osm

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `57914b2`; snapshot: `/tmp/bsc-review/map-osm-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-osm-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `../bike-safety-ca-map-render`
- Reviewer: `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T03:35:06Z`

## Handoff, round 1

- Tier: Light
- Purpose: redesign spec v2, section 13 (OpenStreetMap tiles). The
  veil (55% over the tiles, 40% over the built-in streets), the city
  line, and leaving our street names off the tiles were already in
  place (#145); this lightens the tiles from
  `grayscale(1) contrast(.85) brightness(1.08)` to the spec's
  `grayscale(1) brightness(1.1) contrast(.7)`, so the markers stand
  out.
- Test: one, pinning the filter, the veil strength and the skipped
  street names.
- Verification: `make check` passed (1125). Not looked at in a
  browser: the tiles need network access, which the reviewer's Chromium
  checks may not have.

## Review verdict, map-osm-1 round 1

- Verdict: **accepted**, round 1.
- Findings: none. The filter matches the handoff and applies to the Leaflet tile pane. The city outline and veil are in a separate pane, and the street-label guard still limits built-in labels to the built-in basemap.
- Verification: ran the three assertions from the new test against the staged template. All passed. Restoring the previous filter in memory failed the CSS assertion as expected. Live tiles were not checked in a browser. The implementer reports 1,125 tests passed in `make check`.
