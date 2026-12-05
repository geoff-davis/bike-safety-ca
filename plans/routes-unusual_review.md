# Review record: routes-unusual

- Loop ID and round: `routes-unusual-1`, round 1 of at most 3
- Implementer: `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-routes-unusual`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Base commit: `5a6e311` (main)
- Expires (UTC): `2026-12-05T01:15:58Z`
- Status: accepted in round 1
- Next action: commit, push and merge (the user said so)

## Handoff, round 1

- Snapshot: `/tmp/bsc-review/routes-unusual-r1/`.
- Tier: Light (configuration only)
- Intended behavior: `site/cities.yaml` points the four non-San Francisco route studies at walkbike-routes' new exports (`*_2026-12-04c`), which add an "Unusually many crashes" layer from bike-safety-ca's re-fitted rankings; per walkbike, the crash forecast is the only data file that differs from the exports they replace. San Francisco stays on `sf_stations_2026-12-04b` until walkbike's rerun of its routes is finished and checked.
- The site does not read `crash_layers`; a mix of cities with and without the layer needs no code change.
- Verification: `make check` passed. A full build into a scratch folder: 23 pages; the four new route maps carry the layer's label, San Francisco's does not.

## Review, round 1 of 3

Loop `routes-unusual-1`. **Verdict for round 1: Accepted.**

No correctness findings. I parsed the staged YAML and compared it with the base reconstructed from the diff. Exactly four paths change to the intended `2026-12-04c` exports: Los Altos schools and downtown, Mountain View schools and Palo Alto schools. San Francisco remains on `sf_stations_2026-12-04b`.

The snapshot's site builder copies each map using its export manifest and does not require a common set of crash layers. The implementer's full-build check reports the new layer on the four updated maps. My verification was limited to the staged config and source.
