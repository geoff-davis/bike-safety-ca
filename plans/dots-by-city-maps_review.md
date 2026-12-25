# Review: dots-by-city-maps

## Current state

- Status: complete, accepted in round 1
- Next action: none
- Base commit: `3026fab`; snapshot: `/tmp/bsc-review/dots-by-city-maps-r1/`
- Open findings: none
- Decisions needed from the user: none (the user asked for the merge, the redraw, this change and the publish)

## Loop

- Loop ID and round: `dots-by-city-maps-1`, round 1 of at most 3
- Implementer: `bsc-implementer` (Claude), pane `wF:p9`
- Reviewer (every round): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-25T20:57:20Z`

## Handoff, round 1

- Tree: `bfb64a5d9c148dcc3b8532fa282e504166fab19c`
- Tier: Standard
- Intended behavior and acceptance criteria: `site/cities.yaml` points all 22
  cities at map folders redrawn from `ff7055f`, whose tree is the same as the
  merged `main` `3026fab` (PR 533). Each is the old folder's name with the date
  `2026-12-25b` for `2026-12-24c`. No other setting changes.
- Changed areas: 22 `folder:` lines.
- Verification, run by the implementer. `make check` passed (2,844 tests). The
  new folders against the live ones, all 22:
  - rankings, corner states, street notes, change figures, summary tables and
    the lists are the same byte for byte (compared before this handoff);
  - the crashes, corners, rankings and marks inside each map are the same;
  - the text of all 109 PDFs is the same apart from the print date, the key's
    reworded line on small dots, and where lines break; page counts are the same.
  A trial build from the same content: 328 pages, none added or removed, all
  254 published corner addresses present, no report or findings pages, indexing
  off.
- Condition inventory: configuration only; the site build checks the folders.
- Settled decisions (do not re-report): the folders are not in the snapshot and
  hold crash records, so they are not for review.
- Known limitations and out of scope: publishing.

## Verdict, dots-by-city-maps-1, round 1

- Tree: bfb64a5d9c148dcc3b8532fa282e504166fab19c
- No findings. I reconstructed the base YAML from the staged diff. Replacing exactly 22 folder suffixes from 2026-12-24c to 2026-12-25b reproduced the staged file byte for byte. Both versions parsed, all 22 new paths are distinct, and indexing remains off.
- The staged diff passed the reverse application check. I reviewed the configuration only and did not access the generated folders or repeat the site build.
- Verdict: accepted
