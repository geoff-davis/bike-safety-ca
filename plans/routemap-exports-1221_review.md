# Review: routemap-exports-1221

## Loop

- Loop ID and round: `routemap-exports-1221-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-routemap-1221`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-21T17:03:59Z`

## Handoff, round 1

- Base commit: `1a1fea39ec7f21aec24dc0f7b4beb8fdee7fdd48` (main after #477, the
  route-map pop-up export)
- Snapshot: `/tmp/bsc-review/routemap-exports-1221-r1` (tree/, staged.diff)
- Tree: `e2ab3370782e4c8d5f9873940922eb4b0eaa5796`
- Tier: Small
- Intended behavior: `site/cities.yaml` only, 25 lines changed.
  - The 14 `routes:` entries move from
    `../walkbike-routes-reports/<study>_2026-12-19/site` to
    `<study>_2026-12-21/site`: the same studies re-exported after
    walkbike-routes PR 207, whose route maps draw their three crash layers from
    the site's `crash-map-popups.json` (#477) with the crash map's pop-ups and a
    "See this on the crash map" link. No new routing runs; every export has the
    same file count as its 12-19 one.
  - The 11 cities with routes move their `folder:` from
    `output/<city>_rf_2026-12-19` to `output/<city>_rp_2026-12-21`. The site
    build refuses corner states decided from other route folders
    (`corner_states.check_inputs`, "run the report step again with --routes"),
    so each new folder is a copy of the old one with `report map --pdf` rerun
    with the 12-21 `--routes`. Compared with the old folders:
    `corner_states.json` is the same apart from `routes` and the `order.watch`
    key that #474 dropped; `crash_movement_map.html` is the same apart from
    the folder paths; the PDFs have the same text apart from the print date.
- Verification:

  | Check | Revision | Result | Run by |
  | --- | --- | --- | --- |
  | `make check` | staged tree | 2330 passed | implementer |
  | Plain site build (`python -m bike_safety_ca.site`, no `--reports`) | staged | 314 pages; no `report/`, `slides/`, briefing or residents' pages; `X-Robots-Tag: noindex`; all 240 addresses in `site/published-corners.txt` present | implementer |
  | All 14 route maps at 390 px, headless Chrome, crash layers on | staged build | pop-up file drawn in all 14, marks drawn = file counts, no page errors, "Crash map" in the top bar, the panel's crash-map link by the summary on a phone | implementer |
  | Pop-up text against the crash map's, Mountain View schools, Los Altos schools, SF stations | staged build | the same words for the largest stand-out, a 2-crash "too few to be sure" corner, a changed corner with its dated note, risky rank 1 and unranked, an intersection's crashes; a crash away from an intersection gives the crash map's first three lines. The crash map adds only its own links and chart. Each "See this on the crash map" opens that place on the same city's crash map; Back returns | implementer |
  | Stand-out rings = crash map's stand-out list + changed corners still watched | staged build | Berkeley 37 + 4, Los Altos 10 + 1, SF 250 + 1, Mountain View 9 + 0; numbered 1..N with no gap | implementer |
  | Against a build of 38aaee1 (live) | staged build | added: the 11 `crash-map-popups.json`; changed: all 230 route-study pages, 22 crash maps (#476's bar CSS), style.css (#475), PDFs (print date only), search.json (order only), 4 deck .webp (known nondeterminism); corner and city pages unchanged | implementer |

  The output folders and the built site are not in the snapshot (they hold
  crash records).
- Settled decisions: Geoff asked to re-export and publish (2026-12-20). This
  PR is opened, not merged, and nothing is published without his own word.
- Known limitations: the 11 other cities keep their `_rf_2026-12-19` folders
  (no route studies).

## Verdict, routemap-exports-1221-1, round 1

- Tree: e2ab3370782e4c8d5f9873940922eb4b0eaa5796
- No blocking findings. I parsed the YAML and verified all 14 distinct studies move to the December 21 exports together with their 11 host cities’ report folders. The other 11 cities retain their December 19 folders and `public` remains false.
- Reversing just those 25 path substitutions reproduced the base blob ID in the diff. The staged blob ID and reverse patch check also passed. I relied on the handoff for the external folders, site build and browser checks, which are outside the snapshot.
- Verdict: accepted
