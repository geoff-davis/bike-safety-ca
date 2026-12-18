# Review: border-batch2

## Current state

- Status: accepted (border-batch2-1, round 1)
- Base commit: `aedbe3ce285651106d28b560eacfc5ec0c1e213c` (origin/main); snapshot: `/tmp/bsc-review/border-batch2-r1/`
- Decisions needed from the user: none

## Loop

- Loop ID and round: `border-batch2-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-border-batch2`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Started (UTC): `2026-12-11T07:07:36Z`; expires (UTC): `2026-12-11T08:07:36Z`

## Handoff, round 1

Tree: 8c37a762548ac7e6132b355c0d474075fe9b5dea

- Tier: Standard (config only)
- Intended behavior: the border margin (#268) and the two-county join (#269)
  for two more site cities. Each config lists its neighbours on the city line,
  plus `Unincorporated`, and sets `area_margin_m: 150`:
  - San Francisco: Brisbane and Daly City (San Mateo County); its tables are
    its own and the San Mateo County tables joined with `crashes.combine`, so
    San Mateo County land beside the line (Broadmoor) is in the area too.
  - San Mateo: Belmont, Burlingame, Foster City, Hillsborough.
  Every crash table was built with the city's street table (`crashes merge
  --streets`), as the guide says.
- Changed areas: `config/{san_francisco,san_mateo}.yaml`.
- Verification: `make check` | staged tree | 1,720 passed | bsc-implementer-4.
  Real data (counts only), bike crashes at city corners before -> after:
  San Mateo 181 -> 184; San Francisco 4,845 -> 4,844 (newer tables; corners in
  the model 7,094 -> 7,146).
- Settled decisions: margin 150 m as for the other border cities.

## Verdict, border-batch2-1, round 1

Accepted for border-batch2-1, round 1.

The San Francisco and San Mateo configs match the handoff's city lists and 150 m margin. Synthetic boundary probes verified that the margin includes eligible unincorporated land and excludes unlisted cities and points beyond 150 m. The San Francisco probe exercised unincorporated land across the county line. All 264 targeted area, config, combine, ranking and site tests passed. Verification of the real-data rebuilds and San Francisco's combined county tables relies on the implementer's handoff.
