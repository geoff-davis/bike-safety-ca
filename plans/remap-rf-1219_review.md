# Review: remap-rf-1219

## Loop

- Loop ID and round: `remap-rf-1219-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-rf-pointer`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-20T03:17:36Z`

## Handoff, round 1

- Base commit: `a90010b0d66ed6d8dacb5585dec9a9a22a65619b` (main after #468 report fixes and #469 log)
- Snapshot: `/tmp/bsc-review/remap-rf-1219-r1` (tree/, staged.diff)
- Tree: `fa476fa1b4681e8bf29306b7ed2bb654c50e603e`
- Tier: Small
- Intended behavior: point the 22 cities' folders in `site/cities.yaml` at
  `output/<city>_rf_2026-12-19`, whose crash maps were rebuilt with main
  a90010b so they carry #468's map template change (in a report's picture a
  W label keeps off a changed corner's ring). Each new folder is a copy of the
  city's current folder (`_rm_2026-12-19` for 10 cities, `_st_2026-12-19`
  for 12, corridors included) with `report map` rerun. Only the folder suffix
  changes: 22 cities, 44 lines.
- Verification: `make check` passed (2315). Plain site builds from main's
  file and from this file, same code: 314 pages each; no report, slides,
  briefing or residents' pages; noindex header; all 240 addresses in
  `site/published-corners.txt` present. Every HTML page is byte-identical
  except the 22 crash maps, whose line diff is the same in all 22 (one md5):
  the #468 template code, gated on `window.REPORT_MARKS`, which no site page
  sets. The 109 PDFs that differ have identical text; search.json has the same
  entries (order only) and three deck .webp files differ, both known
  nondeterminism. The output folders are not in the snapshot (they hold crash
  records).
- Settled decisions: Geoff said to merge #468 and #469. The pointer PR is
  not merged without his own word.

## Verdict, remap-rf-1219-1, round 1

- Tree: fa476fa1b4681e8bf29306b7ed2bb654c50e603e
- The reverse diff check passed. I parsed the YAML and verified all 22 distinct folder paths against the diff. Only the suffix changed, from 10 rm and 12 st folders to rf, preserving each prefix and the 2026-12-19 date. The public flag remains false. No findings.
- I relied on the implementer's comparisons for the generated outputs outside the snapshot. The merge remains on hold pending Geoff's approval.
- Verdict: accepted
