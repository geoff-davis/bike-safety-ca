# Review: routes-06e

## Current state

- Status: complete
- Next action: none (accepted in round 1)
- Base commit: `f178d75`; snapshot: `/tmp/bsc-review/routes-06e-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `routes-06e-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `../bike-safety-ca-routes-06e`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-07T02:01:35Z`

## Handoff, round 1

- Tier: Small
- Intended behavior: the site takes walkbike-routes' exports of
  2026-12-06e for all 12 route studies, which name the crash layer and its
  credit "Recorded bike crashes" in place of "cyclist". `site/cities.yaml`
  points each `routes:` entry at `<study>_2026-12-06e/site` in place of
  `_2026-12-06d` (#142). Nothing else changes.
- Verification:
  - `make check` | worktree, staged | passed | none | bsc-implementer.
  - Outside the snapshot, not for the reviewer to open: each export passes
    `new_city.routes_problems`; a full site build has the same page count
    per study as with 06d, no page saying "cyclist crash", and no broken
    internal links.
- Settled decisions: credits are copied word for word; nothing here
  matches the layer name or credit text.
- Known limitations: the export folders live outside this repository.

## Review, round 1 of 3

Loop `routes-06e-1`. **Round 1 verdict — Accepted.**

The structured YAML comparison found exactly 12 route export revisions from `2026-12-06d` to `2026-12-06e`, preserving the city assignments, study names and ordering. The loader resolved all 12 paths against synthetic sibling exports, and the Credits page rendered the supplied “Recorded bike crashes” wording.

All 89 site tests passed with warnings treated as errors. Verification of the live exports and wording across the full site comes from the implementer's build checks above. No findings.
