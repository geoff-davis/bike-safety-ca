# Review: border-batch1

## Current state

- Status: accepted (border-batch1-1, round 1)
- Base commit: `aedbe3ce285651106d28b560eacfc5ec0c1e213c` (origin/main); snapshot: `/tmp/bsc-review/border-batch1-r1/`
- Decisions needed from the user: none

## Loop

- Loop ID and round: `border-batch1-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-border-batch1`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Started (UTC): `2026-12-11T07:01:05Z`; expires (UTC): `2026-12-11T08:01:05Z`

## Handoff, round 1

Tree: 963006e0da72806fc4b67750cc61b5d4301ab3db

- Tier: Standard (config only)
- Intended behavior: the border margin (#268) and the two-county join (#269)
  applied to four site cities. Each config lists the neighbours it shares a
  line with, plus `Unincorporated`, and sets `area_margin_m: 150`, so the
  area is the city and 150 m around it, kept within those cities and county
  land:
  - Oakland: Alameda, Berkeley, Emeryville, Piedmont, San Leandro.
  - Berkeley: Albany, Emeryville, Oakland (Kensington, in Contra Costa
    County, left out).
  - Menlo Park: Atherton, East Palo Alto, Palo Alto (Santa Clara County),
    Portola Valley, Redwood City, Woodside; its tables are the San Mateo and
    Santa Clara County tables joined with `crashes.combine`.
  - Redwood City: Atherton, Menlo Park, San Carlos, Woodside.
  Every crash table was built with the city's street table (`crashes merge
  --streets`), as the guide says.
- Changed areas: `config/{oakland,berkeley,menlo_park,redwood_city}.yaml`.
- Verification: `make check` | staged tree | 1,720 passed | bsc-implementer-4.
  Real data (counts only), bike crashes at city corners before -> after:
  Menlo Park 240 -> 241, Redwood City 359 -> 363, Oakland 1,497 -> 1,515,
  Berkeley 1,124 -> 1,129; corners in the model grew in each.
- Settled decisions: margin 150 m as for Palo Alto and the #268 cities; the
  Contra Costa side of Oakland and Berkeley left out (hills, few shared streets).

## Verdict, border-batch1-1, round 1

Accepted for border-batch1-1, round 1.

The four staged configs match the listed neighbours and set a 150 m margin. Synthetic boundary probes with all four configs verified coverage inside listed cities, coverage of eligible unincorporated land, and exclusion of unlisted cities and points outside the margin. The Menlo Park probe also exercised unincorporated land in the second county. All 264 targeted area, config, combine, ranking and site tests passed. Verification of the real-data rebuilds and Menlo Park's combined county tables relies on the implementer's handoff.
