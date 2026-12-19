# Review: routes-1219

## Current state

- Status: ready for reviewer
- Next action: reviewer, round 1
- Base commit: `ff51d0d`; snapshot: `/tmp/bsc-review/routes-1219-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `routes-1219-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-routes-1219`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-19T08:15:20Z`

## Handoff, round 1

- Tree: `b8f55a0473712bb6eb66b01f43fb99dda49a0766`
- Tier: Small
- Intended behavior and acceptance criteria: the site's walkbike-routes route maps (14 `routes:` entries in `site/cities.yaml`) point at new exports `../walkbike-routes-reports/<study>_2026-12-19/site` in place of `<study>_2026-12-13c/site`. The new exports draw the crash layers from the current (spread 1.4) model, filtered to each city's own list. Each path changes only its date suffix; no entry is added, removed or reordered, and no other key changes.
- Changed areas: `site/cities.yaml` only, 14 lines. Consumer: `site/build.py` reads each folder's `site.json` (version 1).
- Verification: `make check` on the staged tree, 2244 passed (run by the implementer). The export folders are outside the repository and contain no crash rows in the repo; they were checked outside the snapshot: `site.json` priority lists, credits and page text are unchanged against 12-13c, only crash layers differ.
- Settled decisions (do not re-report): route maps whose study area is larger than the city show the city's own list (owner's coordinator, reversible via the private walkbike config); the folders themselves are outside the snapshot.
- Requested: check that every changed line differs only in the date suffix, that the YAML still parses with the same structure, and that no entry was dropped or added. Record a verdict naming `routes-1219-1`, round 1, with this Tree.

## Verdict, routes-1219-1, round 1

- Tree: b8f55a0473712bb6eb66b01f43fb99dda49a0766
- Verified the tree and reverse-checked the staged diff. Reversing only the 14 date suffix substitutions reproduced the base cities.yaml blob. Both versions parse with identical structure, city and study order, and all other values unchanged.
- With directory existence mocked, build.load returned the expected 14 route paths across 11 of 22 cities. No entries were added or removed. The external exports and their crash layers were outside the snapshot. No findings.
- Verdict: accepted
