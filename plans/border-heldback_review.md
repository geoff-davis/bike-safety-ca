# Review: border-heldback

## Current state

- Status: accepted (border-heldback-1, round 2)
- Base commit: `732b24ae7715b79e08d23a4cfbf2c58e28196e5a` (origin/main); snapshot: `/tmp/bsc-review/border-heldback-r2/`
- Decisions needed from the user: none

## Loop

- Loop ID and round: `border-heldback-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-border-heldback`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Started (UTC): `2026-12-11T15:27:42Z`; expires (UTC): `2026-12-11T16:27:42Z`

## Handoff, round 1

Tree: 0624e5cf7206256cfa10f4fe2f7588fc7e5cede3

- Tier: Standard (configs, one test, site list)
- Intended behavior: the border margin and neighbours' crashes (as in the
  border-batch1 and border-batch2 configs) for ten cities the evaluation held
  back, without changing anything the evaluation reads. The evaluation reads
  `config/held_back/selection/` and `final_test/` with a non-recursive
  glob, so each city gets a site-only copy in `config/held_back/site/`: the
  held-back config unchanged except for more `ccrs_cities` (neighbours plus
  `Unincorporated`) and `area_margin_m: 150`. `site/cities.yaml` now
  points those ten cities at the copies. Neighbours:
  - Alameda: Oakland. Concord: Clayton, Martinez, Pleasant Hill, Walnut Creek.
  - Fairfield: Suisun City, Vacaville. Napa: American Canyon.
  - Fremont: Milpitas, Newark, San Jose, Union City (Alameda and Santa Clara
    County tables joined with `crashes.combine`).
  - Hayward: San Leandro, Union City. Pleasanton: Dublin, Livermore.
  - Richmond: El Cerrito, Pinole, San Pablo.
  - San Rafael: Corte Madera, Larkspur, San Anselmo.
  - Santa Rosa: Rohnert Park, Sebastopol, Windsor.
  The new test checks that each copy equals its held-back config outside
  those two settings, adds cities only, and that the held-back config has no
  margin. The tables are built into `data/processed/<city>_border`, so the
  evaluation's own tables (and the crash-table hash its manifest records) stay
  as they were.
- Changed areas: `config/held_back/site/*.yaml` (new), `config/held_back/README.md`,
  `site/cities.yaml`, `tests/test_config.py`.
- Verification: `make check` | staged tree | 1,730 passed | bsc-implementer-4.
- Settled decisions: site-only copies rather than editing the held-back
  configs (the user chose to keep the held-out test valid); 150 m margin as
  for the other border cities; Santa Clara (city) left for later.

## Verdict, border-heldback-1, round 1

Accepted for border-heldback-1, round 1.

All ten site entries resolve to the intended copies. The staged diff leaves the evaluation directories untouched, and the existing evaluation discovery reads the original configs from those directories. Synthetic boundaries exercised the 150 m margin for all ten configs, including eligible unincorporated land in Fremont's second county. All 274 targeted area, config, combine, ranking and site tests passed. The review used the staged files and synthetic inputs. The existing site artifact paths are kept, so the generated reports and maps at those paths supply the published border coverage.

## Handoff, round 2

Tree: ceba5b6a6b16c119b87f30ceb10a65d6b730c3a6

- Change since round 1 (accepted): Santa Clara (city, final test set) added
  the same way, at the user's request: `config/held_back/site/santa_clara.yaml`
  with Cupertino, San Jose, Sunnyvale and `Unincorporated`, a 150 m margin,
  from the Santa Clara County table; `site/cities.yaml` points at it.
  `config/held_back/final_test/santa_clara.yaml` is unchanged.
- Verification: `make lint`, `make typecheck`, `tests/test_config.py` and
  `tests/test_combine.py` (122 passed) | staged tree | bsc-implementer-4.

## Verdict, border-heldback-1, round 2

Accepted for border-heldback-1, round 2.

The Santa Clara site entry resolves to its new config, which adds Cupertino, San Jose, Sunnyvale and unincorporated county land with a 150 m margin. A synthetic boundary probe verified the margin and exclusion of unlisted cities. The staged diff leaves the original final-test config untouched, and evaluation discovery still selects it. All 275 targeted area, config, combine, ranking and site tests passed. Verification covered the staged configuration and synthetic inputs.
