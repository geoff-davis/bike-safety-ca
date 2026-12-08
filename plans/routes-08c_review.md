# Review: routes-08c

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `796884f`; snapshot: `/tmp/bsc-review/routes-08c-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `routes-08c-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-routes-08c`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T18:30:09Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria: `site/cities.yaml` points all
  12 route studies at walkbike-routes' exports of 2026-12-08c
  (`<study>_2026-12-08c/site`) in place of 2026-12-08b. Per walkbike-routes,
  only the route map page changed (PR #138: a source list longer than three
  printed lines goes to a second printed page under a Sources heading, page 1's
  foot says "Sources: on page 2"; PR #137: a tiny counted total shows as
  "fewer than 1"). `site.json` is identical to 08b's.
- Changed areas: `site/cities.yaml` only (12 lines).
- Pattern inventory: all 12 `_2026-12-08b/site` entries changed; none left.
- Verification:

  | Command | Revision | Result | Run by |
  | --- | --- | --- | --- |
  | each 08c `site/site.json` exists and is byte-identical to its 08b one | exports on disk | all 12 identical | implementer |
  | `python -m bike_safety_ca.site --config site/cities.yaml --root ../bike-safety-ca --out <scratch>` | staged | wrote 48 pages; Los Altos schools route map carries "Sources: on page 2" | implementer |
  | `make check` | staged on `796884f` | exit 0, 1162 passed | implementer |

- Settled decisions (do not re-report): the user asked for the switch; the
  exports are outside this repository and are not part of the snapshot.
- Known limitations and out of scope: the export contents (walkbike-routes'
  own review); publishing.

## Review verdict, routes-08c-1 round 1

**Accepted.** No blocking findings.

The staged `site/cities.yaml` switches all 12 studies across 11 cities to `2026-12-08c`. Reversing just those suffixes reproduces the base blob ID. The staged loader parsed all 22 cities and opened the expected 12 manifests using synthetic fixtures. Verification of the external exports and the full site build is from the implementer's handoff.
