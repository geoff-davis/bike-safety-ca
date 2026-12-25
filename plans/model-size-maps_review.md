# Review: model-size-maps

## Current state

- Status: complete, accepted in round 1
- Next action: none
- Base commit: `7a9c5d5`; snapshot: `/tmp/bsc-review/model-size-maps-r1/`
- Open findings: none
- Decisions needed from the user: none (the user asked for the merge, the redraw, this change and the publish)

## Loop

- Loop ID and round: `model-size-maps-1`, round 1 of at most 3
- Implementer: `bsc-implementer` (Claude), pane `wF:p9`
- Reviewer (every round): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-25T21:41:11Z`

## Handoff, round 1

- Tree: `1a9c685ad4e88eb28b546668edaa17bcf70fcf91`
- Tier: Standard
- Intended behavior and acceptance criteria: `site/cities.yaml` points all 22
  cities at map folders redrawn with the code of the merged `main` `7a9c5d5`
  (PR 536; compared by git tree). Each is the old folder's name with the date
  `2026-12-25c` for `2026-12-25b`. No other setting changes.
- Changed areas: 22 `folder:` lines.
- Verification, run by the implementer. Lint, types and the tests outside the
  slow set pass. The new folders against the live ones, all 22: rankings, lists,
  summary tables and other data files are the same byte for byte, as are the
  crashes, corners and rankings inside each map. The text of the PDFs differs
  only in numbers placed on the maps and where lines break. San Francisco,
  Berkeley, Los Altos and Oakland were looked at in Chrome at zooms 12 to 16,
  390 and 1200 px: sizes, order, number limits, the key and pop-ups opened from
  the list are right, and the recorded-crashes view is the same as the live one.
- Condition inventory: configuration only; the site build checks the folders.
- Settled decisions (do not re-report): the folders are not in the snapshot and
  hold crash records, so they are not for review.
- Known limitations and out of scope: publishing.

## Verdict, model-size-maps-1, round 1

- Tree: 1a9c685ad4e88eb28b546668edaa17bcf70fcf91
- No findings. I reconstructed the base YAML from the staged diff. Changing only the 22 folder suffixes from 2026-12-25b to 2026-12-25c reproduced the staged file byte for byte. Both versions parsed, all 22 paths remain distinct, and indexing remains off.
- The staged diff passed the reverse application check. I reviewed the configuration only. I did not access the generated folders or repeat the site build.
- Verdict: accepted
