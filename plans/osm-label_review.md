# Review: osm-label

## Current state

- Status: complete (round 2 accepted)
- Next action: commit when the user asks
- Base commit: `8343ba4`; snapshot: `/tmp/bsc-review/osm-label-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `osm-label-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-osm-label`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-01T19:13:48Z`

## Handoff, round 1

- Tier: Small
- Intended behavior: the crash map's background switch labels the tile layer
  "OpenStreetMap" when the page is served (as on the public site, where
  the tiles load; Geoff checked them over a local server), and
  "OpenStreetMap (needs a web server)" when opened from `file://`, where
  OpenStreetMap refuses tile requests without a referrer. Before, it always
  said "OpenStreetMap tiles (need a web server)". Uses an ES2015 computed
  key in the object passed to `L.control.layers`.
- Changed: `report/movement_map.html` (one line), the same line in the
  generated demo `docs/demo/crash_movement_map.html`, one test.
- Verification: `make check` 751 passed (implementer).
- Not exercised: the label in a browser (the node stand-in does not model
  the layer control); the expression is a plain ternary on
  `location.protocol`.

## Review — osm-label-1, round 1

Verdict: **accepted, round 1**. No findings.

The production template and synthetic demo contain the identical changed layer-control call. Executed both actual calls in Node with a layer-control stand-in for `file:`, `http:` and `https:`. All six cases expose the expected computed option label; layer object identity, the built-in option, target map and control settings remain unchanged. The changed Python test module compiles.

No browser rendering or tile requests were performed, so tile-service behavior is not independently verified here. The implementer's reported 751-test suite was not independently rerun. No protected paths, records or real maps were opened.

Ledger: no findings; osm-label-1 accepted at round 1. Implementer releases the reviewer lock. Acceptance does not authorize commit, push, merge, publication or deployment.

## Handoff, round 2

- Added (Geoff's request): each city page gets a line under its summary,
  "On this page: Crash map · Getting to school and around town · Hospital
  injuries", linking to `#crashes`, `#routes` and `#hospital`; the three
  headings carry those ids. `site/build.py` (`city_page`), one CSS rule,
  one test assertion (each link and its target id are on the page). The
  link check already skips fragment-only links.
- Verification: `make check` 751 passed; real site rebuilt, checks pass,
  page top checked by screenshot (implementer).

## Review — osm-label-1, round 2

Verdict: **accepted, round 2**. No findings.

Reviewed the added section navigation, matching heading IDs, CSS and test assertion. Executed the actual `city_page` with synthetic data-access/shell stand-ins, both with and without a routes study. Parsed its HTML with the standard-library HTML parser: the three fragment links target exactly one corresponding h2 each, in the intended order, and navigation follows the summary before the first section. Targets remain present when routes are not yet mapped. The scoped CSS rule changes only navigation presentation.

Verified Git blob hashes for both OSM-label HTML files against round 1; they are unchanged from the accepted version. All three changed Python files compile. Full site generation, browser navigation/rendering, the reported 751-test suite and real-site screenshot/rebuild were not independently run. No protected paths, records or real maps were opened.

Ledger: no findings; osm-label-1 accepted at round 2. Implementer releases the reviewer lock. Acceptance does not authorize commit, push, merge, publication or deployment.
