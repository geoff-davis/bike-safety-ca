# Review handoff: routes-13c

- Implementer: bsc-implementer-5 (pane wF:p9)
- Reviewer: bsc-reviewer
- Loop: routes-13c, 3 rounds max, 60 minutes from the round 1 send
- Base commit: 12ca17044f65ce5a694e700c868b5a2ae0583daf
- Snapshot (round 1): /tmp/bsc-review/routes-13c-r1 (`staged.diff`, `tree/`)
- Tree: dc0c509e9b0e62c8ae18fa87758327117009b942

## What the change does

`site/cities.yaml` only: the 14 route-study entries move from the walkbike
exports `<study>_2026-12-13b/site/site.json` to `<study>_2026-12-13c/site/site.json`.
walkbike-routes re-rendered every study after its PRs 197 and 198, so the 13c
pages say "Modeled" (US spelling) where 13b said "Modelled". Nothing else
changes: same studies, same order, same keys.

## Checks run

- All 14 `../walkbike-routes-reports/<study>_2026-12-13c/site/site.json` files exist.
- No 13c page contains the word "modelled" (case-insensitive).
- A scratch site build from the staged config wrote with no error and no page
  in it contains "modelled"; the build was deleted afterwards.
- `make check`: 1876 passed.

## Settled decisions

- The exports themselves live outside this repository and are not part of the review.

## Rounds

## Verdict, routes-13c, round 1

- No blocking findings. All 14 route studies across 11 cities changed only the export suffix from 13b to 13c. Study names, order and keys are unchanged. All 30 targeted site tests passed. The external exports and their rendered wording were outside the review scope.
- Verdict: accepted
