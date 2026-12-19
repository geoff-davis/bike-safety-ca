# Review: remap-cn-1219

## Loop

- Loop ID and round: `remap-cn-1219-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-remap-cn-1219`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-19T18:32:50Z`

## Handoff, round 1

- Base commit: `bba7c81c3e0af3a9a482f1495ae28e302324082d` (main after #459, consecutive stand-out numbers)
- Snapshot: `/tmp/bsc-review/remap-cn-1219-r1` (tree/, staged.diff)
- Tree: `359c288070a987c20fdbce3340ab48e5acf75dcf`
- Tier: Small
- Intended behavior: point the 22 cities' folders in `site/cities.yaml` at
  `output/<city>_cn_2026-12-19`, crash maps rebuilt with main bba7c81 (one
  stand-out order, numbered 1..N). Each new folder is a copy of the
  `_spread_2026-12-19` folder, with `report map` rerun on its own ranking and
  the city's route sites from this file, as for #457. Only the folder suffix
  changes, `_main_2026-12-19` to `_cn_2026-12-19`: 22 cities, 44 lines.
- Verification: `make check` passed (ruff, mypy, 2303 passed). Plain site build
  from this file with main bba7c81: 314 pages; no report, slides, briefing or
  residents' pages; noindex header; all 240 addresses in
  `site/published-corners.txt` present, no new ones. Every city page's
  stand-out rows run 1..N with no gap; each crash map's numbers run 1..N and
  match the city table; 97 corner-page stand-out numbers and every watched
  "still #N of the M" line match the city table. Against the build published
  earlier today, the shared lists hold the same corners and the risky lists are
  identical. The output folders are not in the snapshot (they hold crash
  records).
- Settled decisions: no reports are built; Geoff said to merge and publish
  this numbering change once green.

## Verdict, remap-cn-1219-1, round 1

- Tree: 359c288070a987c20fdbce3340ab48e5acf75dcf
- The reverse patch passed. All 22 distinct city IDs map to unique folders with matching city prefixes. Replacing the 22 _cn_2026-12-19 suffixes with _main_2026-12-19 reproduced the base file’s blob ID. Routes, report flags and indexing settings are unchanged.
- The site loader passed with output directory existence simulated. The snapshot excludes the generated maps, so I did not repeat the site build or independently verify the rendered numbering. No blocking findings.
- Verdict: accepted
