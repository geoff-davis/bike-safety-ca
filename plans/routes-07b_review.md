# Review: routes-07b

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `893a4fe`; snapshot: `/tmp/bsc-review/routes-07b-r1/`
- Open findings: none yet
- Decisions needed from the user: none (Geoff asked for the switch)

## Loop

- Loop ID and round: `routes-07b-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `../bike-safety-ca-routes07b`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T02:29:08Z`

## Handoff, round 1

- Tier: Light
- Purpose: point the site's 12 route studies at walkbike-routes' exports
  of 2026-12-07b (route map redesign and danger layer; same routes and
  scoring as 2026-12-06e). Only `site/cities.yaml` changes: 12 paths,
  `_2026-12-06e/site` to `_2026-12-07b/site`.
- Verification:
  - `make check` | worktree | 1122 passed | none | bsc-implementer.
  - By bsc-implementer-2, before handing the task over: the 12
    `site.json` files match 06e (normalised JSON, no difference); every
    file they list exists; a full site build from this config ran with
    no errors and wrote `fonts/public-sans-latin.woff2` at the site
    root, which the new maps link.
  - The export pages link `/fonts/public-sans-latin.woff2` (checked in
    one study).
- The exports live outside this repository; the reviewer need not open
  them. Nothing is published.

## Review, round 1

**Verdict — accepted (routes-07b-1, round 1 of 3).**

All 12 configured route paths move from the 2026-12-06e to the matching 2026-12-07b study. The staged configuration loaded all 22 cities against temporary output folders, and all 95 focused site tests passed with warnings treated as errors.

The implementer's full build and export-file checks cover the external study files. The snapshot confirms the builder's root font path matches the path reported in the handoff.
