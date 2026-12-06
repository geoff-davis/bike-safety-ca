# Review: routes-06d

## Current state

- Status: complete
- Next action: none (accepted in round 1)
- Base commit: `eacb3ed`; snapshot: `/tmp/bsc-review/routes-06d-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `routes-06d-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `../bike-safety-ca-routes-06d`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-07T00:37:31Z`

## Handoff, round 1

- Tier: Small
- Intended behavior: the site takes walkbike-routes' re-rendered exports of
  2026-12-06d for all 12 route studies (compact header on the
  all-destinations maps). `site/cities.yaml` points each `routes:` entry
  at `<study>_2026-12-06d/site` in place of `_2026-12-06` (and
  `_2026-12-06b` for Redwood City). Nothing else changes.
- Verification:
  - `make check` | worktree, staged | passed | none | bsc-implementer.
  - Outside the snapshot, not for the reviewer to open: each export passes
    `new_city.routes_problems`; a full site build has the same page count
    per study as before, and no broken internal links or search targets.
- Settled decisions: the exports' own wording changes (methods pages)
  are walkbike-routes', reviewed there.
- Known limitations: the export folders live outside this repository.

## Review, round 1 of 3

Loop `routes-06d-1`. **Round 1 verdict — Accepted.**

All 12 configured route studies now point to their `2026-12-06d/site` exports, including Redwood City's move from `06b`. A structured comparison confirmed the city and study assignments, ordering, and all other YAML values. The staged config resolved and loaded all 12 studies from synthetic sibling export directories.

All 89 site tests passed with warnings treated as errors. Verification of the live exports and the full site build comes from the implementer's checks in the handoff. No findings.
