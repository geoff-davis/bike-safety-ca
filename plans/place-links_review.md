# Review: place-links

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `99946a6`; snapshot: `/tmp/bsc-review/place-links-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `place-links-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-place-links`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-16T23:33:49Z`

## Handoff, round 1

- Tree: `b647c63f2925fbe965a311fe1788c493fd88a8ae`
- Tier: Small
- Intended behavior and acceptance criteria: Geoff found that a findings-deck
  link "See each crash on the crash map" for a corridor (several corners on one
  street) opened the stand-out view zoomed out with nothing open. Every crash-map
  link the city report, briefing, residents' version and findings deck write
  (`city_report.crash_link`) now names a corner with `corner=lat,lon`, so the
  map opens that corner's pop-up: the corner itself for a single-point link at
  the default zoom, and the corridor's first (best-ranked) corner for a
  corridor, whose view still frames all its corners (`stretch`). The crash map
  (`report/movement_map.html`, unchanged) keeps the address's view and puts the
  pop-up where it fits when the address has a view.
- Changed areas: `site/city_report.py` (`crash_link` gains `corner`;
  `place_link` passes the corridor's first corner). Consumers: every
  `crash_link` call in city_report (report, briefing, residents' version) and
  findings_deck via `place_link`.
- Pattern inventory: all 9 `crash_link` calls go through the one change; a
  call with a zoom other than ZOOM and no `corner` names none (none today).
- Verification: `make check` | staged tree | 2029 passed | none | implementer.
  Browser: Berkeley crash map opened at the corridor link with
  `corner=` in the risk/unusual view: pop-up of Dwight Way / Milvia Street open,
  view kept at zoom 14 framing the corridor.
- Settled decisions: a corridor opens its first corner's pop-up (the map opens
  one pop-up only); links stay absolute to the published site.
- Known limitations: a corner that is not on the address's view (a risky-only
  corner under `view=unusual`) opens nothing, as before.

## Verdict, place-links-1, round 1

- No findings. The synthetic findings deck’s list, diagram and caption links all selected the first corner, retained area=all and kept the distinct corridor center at zoom 16. The map uses the same five-decimal coordinate key in both the unusual and risk views. A corner absent from the selected view still cannot open a popup, as documented.
- The staged diff passed the reverse check. All 147 tests in tests/test_actions.py passed across two runs, including the Chrome print test. I inspected the map’s popup handling in source and relied on the implementer’s browser check for the live interaction.
- Verdict: accepted
