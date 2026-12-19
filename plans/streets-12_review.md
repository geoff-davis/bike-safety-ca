# Review: streets-12

## Loop

- Loop ID and round: `streets-12-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-streets-12`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-19T23:15:00Z`

## Handoff, round 1

- Base commit: `6f0bed06f04fcbc9999c17695935b94cff916862` (main after #463)
- Snapshot: `/tmp/bsc-review/streets-12-r1` (tree/, staged.diff)
- Tree: `dc51ed6796d2b3d31591c43d99514d2a0126a2b7`
- Tier: Small
- Intended behavior: Geoff decided every city should have "Streets to study". Ten
  cities had the corridor table (`<folder>/corridors/corridor_forecast_cyclists_city.csv`,
  read by `report/study_streets.py`). For the other twelve (Alameda, Concord,
  Fairfield, Fremont, Hayward, Napa, Pleasanton, Redwood City, Richmond, San
  Rafael, Santa Clara, Santa Rosa) I ran `python -m bike_safety_ca.checks.corridors
  --config <city config> --processed <city tables> --crashes <...>/crashes --out
  <folder>/corridors`, as the ten were made, copied each city's
  `_spread_2026-12-19` folder to `_st_2026-12-19` with the corridors in it, and
  reran `report map` there (same command as the `_rm_` folders, so the map draws
  the streets). This change only points those twelve cities' `folder:` lines in
  `site/cities.yaml` from `_rm_2026-12-19` to `_st_2026-12-19`: 12 lines. The other
  ten cities are unchanged.
- Sanity check of each city's top three (all real in-city arterials; no freeways,
  unnamed or duplicate names): Alameda Central Ave, Buena Vista Ave, Park St;
  Concord Clayton Rd, Willow Pass Rd, Monument Blvd; Fairfield Texas St, Travis
  Blvd, Tabor Ave; Fremont Fremont Blvd, Paseo Padre Pkwy, Stevenson Blvd; Hayward
  Mission Blvd, A St, Hesperian Blvd; Napa Jefferson St, Soscol Ave, Lincoln Ave;
  Pleasanton Santa Rita Rd, Valley Ave, Stoneridge Dr; Redwood City El Camino Real,
  Woodside Rd, Middlefield Rd; Richmond Cutting Blvd, Barrett Ave, 23rd St; San
  Rafael Francisco Blvd East, Second St, Fourth St; Santa Clara El Camino Real,
  Monroe St, Homestead Rd; Santa Rosa Santa Rosa Ave, Sebastopol Rd, College Ave.
  Fremont and Santa Rosa are fitted at corners and between; the other ten fall
  back to recorded crashes between corners (fewer than 100 such crashes), so their
  line says "ranked first for bike crashes", as Menlo Park's and San Mateo's
  already do on main.
- Verification: `make check` passed (2308 tests). Plain site builds from main's
  `cities.yaml` and from this one (same code, base 6f0bed0): 314 pages each,
  noindex header, no report pages, all 240 addresses in
  `site/published-corners.txt` present. Differences: the twelve cities'
  `index.html` gain only the "Streets to study: ..." line (22 city pages carry it
  now, 10 before); their `crash-map.html` change only in `const STUDY=` and
  `const STUDYHOW=`; their 58 PDFs that differ have identical text (first page of
  one rendered identically). Elsewhere: `search.json` differs only in the order
  of two cities' street lists (same sets; the order also differs between two
  builds of main), and some deck `.webp` pictures differ between any two builds,
  including untouched cities. Against `output/site_main_2026-12-19-0a96cbe` every
  page outside the twelve cities is identical apart from those same two kinds.
  In each `_st_` folder, versus its `_rm_` folder: `top_corners.md`,
  `unusual_list.md` and `ranking/corner_states.json` are identical; only the map
  and PDFs changed and `corridors/` was added. The output folders are not in the
  snapshot (they hold crash records).
- Settled decisions: Geoff decided the ranking should exist for all 22 cities;
  hold back any city with an odd top street (none held back). No code change.
  `site/build.py`'s streets line is being changed by another PR (city-sections)
  and is not touched here.

### Verdict, streets-12-1, round 1

- Reviewer: bsc-reviewer-2
- Tree: dc51ed6796d2b3d31591c43d99514d2a0126a2b7
- No findings. The site loader resolved 22 distinct city folders with directory existence mocked. Exactly the requested twelve use their own _st_2026-12-19 paths. Reverting just those twelve suffixes reproduced the base YAML blob ID in the diff. The staged diff reversed cleanly.
- All four tests in tests/test_study_streets.py passed. The generated folders are outside the snapshot, so I relied on the handoff's build comparisons for folder availability, street rankings and rendered output.
- Verdict: accepted
