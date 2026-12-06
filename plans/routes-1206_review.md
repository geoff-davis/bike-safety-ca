# Review: routes-1206

## Loop

- Loop ID and round: `routes-1206-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-routes-1206`
- Reviewer: `bsc-reviewer` (Codex)
- Base commit: `706ed70`; snapshot: `/tmp/bsc-review/routes-1206-r1/`
- Expires (UTC): `2026-12-06T17:15:53Z`

## Handoff, round 1

- Tier: Small (configuration only)
- Intended behavior: Geoff assigned bsc-implementer the routes update.
  walkbike-implementer confirmed that the twelve 2026-12-06 exports in
  `../walkbike-routes-reports` are the set to publish (rebuilt from
  walkbike-routes main with the new crash markers and "the crash model on
  bikesafetyca.org" credit), with `redwood_city_schools_2026-12-06b` in place
  of `..._2026-12-06` (walkbike-routes PR #111). Oakland's export is not used:
  Oakland has no city page yet.
- Changed: `site/cities.yaml` only.
  - Seven route paths move from the 2026-12-05 exports to 2026-12-06
    (Cupertino, Los Altos schools and downtown, Mountain View, Palo Alto, San
    Francisco stations, Sunnyvale).
  - Berkeley, Menlo Park, San Mateo (2026-12-06) and Redwood City (2026-12-06b)
    gain `routes:` entries; they were held out of #121 until these rebuilds.
- Verification:
  - `make check` | worktree | passed | slow deselected | bsc-implementer
  - Real-data site build from this tree: 47 pages, build checks pass; each of
    the eleven route folders has `site/site.json`; page audit of Berkeley's
    city page, the Berkeley, Menlo Park, Redwood City and San Francisco route
    pages and maps, and San Mateo's page at 390 and 1280 px: no problems; the
    route maps carry the new credit wording.

## Review, round 1 of 3

Loop `routes-1206-1`. **Round 1 verdict — Accepted.**

No findings. The catalog advances the seven existing route studies and adds the four approved school exports under the correct cities. Redwood City points at the `2026-12-06b` revision, and Oakland is absent from the catalog. All 78 site tests passed. A 21-city synthetic build used the staged relative export paths and verified all eleven route map links across ten cities. The implementer's build verified the real exports and their credit wording.
