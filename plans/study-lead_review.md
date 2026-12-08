# Review: study-lead

## Current state

- Status: complete
- Next action: commit and open the PR (accepted in round 1)
- Base commit: `a828e6c`; snapshot: `/tmp/bsc-review/study-lead-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `study-lead-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-study-lead`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T21:20Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria (issue #195, from visual QA of
  `main`; the user approved handing it over): a city page's lead sentence,
  which is also its meta description, ended "and how people walk and bike to
  school and around town" for every city with a route study. It now names only
  the trips that city's studies cover, in a fixed order joined by "and": "to
  school" (a study whose destinations are all schools), "to stations" (all
  stations), "around town" (any study of another kind, of mixed kinds or with
  no kinds). With the real config: San Francisco (rail-station study only)
  reads "to stations", Oakland and the other school-only cities "to school",
  Los Altos (schools and downtown) "to school and around town". Cities without
  a study are unchanged (no routes clause, #89/#188).
- Changed areas: `src/bike_safety_ca/site/build.py`: new `_study_kinds`
  (the kinds of trip, from the existing `_noun`), used by the lead and by the
  routes section's "Where people would walk or cycle to ..." sentence and its
  school-guide link, which already worked out the same kinds inline (no change
  in their output). `tests/test_site.py`: the site test's Exampleton study
  names no destination kinds, so its lead is now "around town", as its routes
  section already said ("places around town"); new tests for the lead and
  description with station, downtown and mixed studies, and for
  `_study_kinds`'s order.
- Pattern inventory: "around town" in `build.py` appeared in the two lead
  branches and the routes sentence; all three now come from `_study_kinds`.
- Verification:

  | Command | Revision | Result | Run by |
  | --- | --- | --- | --- |
  | `make check` | staged | 1183 passed | implementer |
  | site built from the staged tree with the real config into a scratch folder; each city page's lead clause | staged | as listed above for all 11 cities with a study; SF's meta description carries the new lead | implementer |

- Settled decisions (do not re-report): "to stations", not "to rail
  stations": the destination kind is `station`, and the routes section already
  says "a station"; a downtown study stays "around town", as the routes
  section words it.
- Known limitations and out of scope: none.

## Review verdict, study-lead-1 round 1

**Accepted.** No blocking findings.

Verified the staged city-page renderer and page shell with synthetic route manifests, with and without a corner ranking. Sixteen render cases covered school, station, other, mixed and unspecified destinations, combined studies, duplicate kinds and no study. The lead and meta description matched, the order was school then stations then around town, and the school-guide link appeared only when the existing school-study condition held. The implementer reported `make check` and the full site-build check passing.
