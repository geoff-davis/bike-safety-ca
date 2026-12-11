# Review: repoint-border

## Current state

- Status: accepted (repoint-border-1, round 1)
- Base commit: `9cbdf059571a12fcdcd6557b1c709afa80f7c234` (origin/main); snapshot: `/tmp/bsc-review/repoint-border-r1/`
- Decisions needed from the user: none

## Loop

- Loop ID and round: `repoint-border-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-repoint-border`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Started (UTC): `2026-12-11T16:04:27Z`; expires (UTC): `2026-12-11T17:04:27Z`

## Handoff, round 1

Tree: 8dea2638820aaeba673f331ca22f6bfce7ba3982

- Tier: Standard (site list only)
- Intended behavior: the site's 21 border cities read the builds made with
  their neighbours' crashes (#268 to #272): `folder:` in `site/cities.yaml`
  moves to `output/<city>_border_2026-12-11` (Menlo Park, Redwood City,
  Oakland, Berkeley, San Francisco, San Mateo and the eleven held-back
  cities) or `output/<city>_placed[2]_2026-12-11` (Palo Alto, Mountain View,
  Cupertino, Sunnyvale: tables placed with the city's streets, #269). No
  other field changes. Each folder exists in the main checkout and was made by
  `make city` with the config the entry names.
- Changed areas: `site/cities.yaml`.
- Verification: `make check` | staged tree | 1,731 passed | bsc-implementer-4.
  `make site` with these entries wrote 49 pages; the crash maps for
  Richmond, Fremont, Palo Alto and Oakland were opened at 390 px, in print
  media and from a corner link on the city page, with no console errors.
- Settled decisions: Palo Alto takes `palo_alto_placed2`, the build after
  the open-land change in #269; outputs stay out of the repository.

## Verdict, repoint-border-1, round 1

Accepted for repoint-border-1, round 1.

The 21 folder edits match the named December 11 rebuilds, including Palo Alto's placed2 output. Each entry's config loads with the expected city and 150 m margin, and the site loader resolves all the new paths against synthetic folders. All 252 targeted site, config and ranking tests passed. Verification of the actual builds and browser checks relies on the implementer's handoff.
