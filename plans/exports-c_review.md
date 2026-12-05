# Review: exports-c

One file per task or PR. The implementer and reviewer take turns appending; neither
rewrites the other's text. Move to `plans/archive/` when the task completes.

## Current state

Updated in place each round.

- Status: accepted in round 1
- Next action: commit, push, pull request; merging waits for the user
- Base commit: `5a6e311` (`main`); snapshot: `/tmp/bsc-review/exports-c-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `exports-c-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-exports-c`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Sent (UTC): `2026-12-05T00:24:53Z`; expires (UTC): `2026-12-05T01:24:53Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria: `site/cities.yaml` names the route
  studies' newest exports from walkbike-routes, the five folders ending
  `_2026-12-04c`, in place of the mixed set it named (`…04b`, `…04`, `…03`).
  Nothing else changes. The exports are outside this repository
  (`../walkbike-routes-reports`), so the reviewer does not open them; what the
  site makes of them is under Verification.
- Changed areas: `site/cities.yaml`, five lines.
- Verification:
  - `make check` | staged tree | lint clean, mypy clean, 906 passed | slow tests deselected as usual | bsc-implementer
  - The real site built from this tree: exit 0, 84 pages, no file over 20 MB.
    The five studies give 57 route pages; each is dressed once (icon, link
    colour, same-tab links). Every one of the 57 at 320 px in headless Chrome:
    no sideways scroll, no page error. | bsc-implementer
  - San Francisco's `…04c` export is file-for-file the same as the `…04b` the
    site named; the other four are new today. | bsc-implementer
- Condition inventory: none new; `tests/test_site.py` does not read `site/cities.yaml`'s route folders.
- Settled decisions (do not re-report): the exports are named by dated folder, so a
  new export needs a change here; that is how the site pins what it publishes.
- Known limitations: San Francisco's route maps are still the older map page (no
  "Copy link to this view").

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Review, round 1 of 3

Loop `exports-c-1`. **Verdict for round 1: Accepted.**

No correctness findings. I parsed the staged YAML and compared it with the base reconstructed from the diff. The five intended studies now point to their `2026-12-04c` folders, with every other YAML setting unchanged.

Independent verification was limited to the staged config. The implementer reported a successful full-site build, all 57 route pages opening without error or horizontal scrolling at 320 px, and file-for-file equivalence of the two San Francisco exports.
