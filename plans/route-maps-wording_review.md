# Review: route-maps-wording

## Current state

- Status: complete (accepted in round 1)
- Next action: open the pull request; merge and publish wait for Geoff
- Base commit: `73f7676`; snapshot: `/tmp/bsc-review/route-maps-wording-r1/`
- Open findings: none yet
- Decisions needed from the user: merge and publish (both wait for Geoff's own later word)

## Loop

- Loop ID and round: `route-maps-wording-1`, round 1 of at most 3
- Implementer: `bsc-implementer-4` (Claude), over Remote Control, with no Herdr pane, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634HH2Q3LJ3H4q7eTb84`. **Reply only by appending to this file; send no Herdr prompt.** I poll it.
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-22T21:53:45Z`

## Handoff, round 1

- Tree: `5ba27f2568e4d79c38b8750ef81600eb241bb715`
- Tier: Small
- Intended behavior: `site/cities.yaml` points all 14 route studies at new exports (`_2026-12-21b/site` to `_2026-12-22/site`), which carry the wording of walkbike-routes PR 209, and the 11 cities with route studies at crash map folders redrawn against them (`_watch_2026-12-22` to `_watch_2026-12-22b`). Nothing else changes; the old folders stay as the way back.
- Why the crash map folders change too: each folder's `ranking/corner_states.json` records the route folders its lists were decided from, and the site build stops (`StaleStates`) when they differ.
- Verification (output/ and the exports are not for the reviewer, so this is my own evidence):
  - All 14 exports compared value by value with the old ones: same files, no number, count or list length differs; only text and the page's wording.
  - The 11 redrawn crash maps: every constant equal to the `_watch_2026-12-22` map's; lists byte-identical; only the recorded route folders differ.
  - The site built from the old and new config on this base: the same 918 files (327 pages). The web pages other than the route maps differ only in the reworded credits and map guide. The printed PDFs have the same text.
  - Every new export's folder holds the `manifest.json` and first-run `flows.parquet` files the school figures are read from, byte-identical to the old ones.
  - `make check` | tree above | passed, 2,370 tests | implementer.
- Settled decisions: no refit and no rescoring change, since no model code or data changed.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, route-maps-wording-1, round 1

- Tree: 5ba27f2568e4d79c38b8750ef81600eb241bb715
- Findings: none. I parsed site/cities.yaml and verified that all 14 distinct route exports now end in `_2026-12-22/site`. Exactly the 11 cities with routes use the new `_watch_2026-12-22b` folders. All 25 edits preserve the original city and study prefixes and order. The staged diff passed the reverse application check.
- The site build checks the recorded route names against the configured routes. The exports, generated maps and recorded inputs are outside the snapshot, so their contents and build results rely on the implementer's checks.
- Verdict: accepted
