# Review: sized-dot-maps

## Current state

- Status: complete, accepted in round 1
- Next action: none
- Base commit: `4409582`; snapshot: `/tmp/bsc-review/sized-dot-maps-r1/`
- Open findings: none
- Decisions needed from the user: none (the user asked for the redraw, the merge and the publish)

## Loop

- Loop ID and round: `sized-dot-maps-1`, round 1 of at most 3
- Implementer: `bsc-implementer` (Claude), pane `wF:p9`
- Reviewer (every round): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-25T20:09:34Z`

## Handoff, round 1

- Tree: `ae1a9af31afe93289ace0e38250b55b5971dacdb`
- Tier: Standard
- Intended behavior and acceptance criteria: `site/cities.yaml` points all 22
  cities at map folders redrawn from `main` `4409582` (PRs 525 to 531), each the
  old folder's name with the date `2026-12-25` for `2026-12-24c`. No other
  setting changes.
- Changed areas: 22 `folder:` lines.
- Verification, run by the implementer. `make check` passed (2,839 tests). The
  new folders against the live ones, all 22:
  - rankings, corner states, street notes, change figures, summary tables and
    the lists are the same byte for byte;
  - the crashes, corners, rankings and marks inside each map are the same;
  - the text of every PDF is the same apart from the date it was printed.
  The site builds: 328 pages, none added or removed, all 254 published corner
  addresses present, no report or findings pages, indexing off. Against the
  published build only the crash maps, their PDFs and pictures differ, and
  street names of equal rank come in another order in the search file.
- Condition inventory: configuration only; the site build checks the folders.
- Settled decisions (do not re-report): the folders are not in the snapshot and
  hold crash records, so they are not for review.
- Known limitations and out of scope: publishing.

## Verdict, sized-dot-maps-1, round 1

- Tree: ae1a9af31afe93289ace0e38250b55b5971dacdb
- No findings. I reconstructed the base YAML from the staged diff and verified that replacing exactly 22 occurrences of 2026-12-24c with 2026-12-25 reproduces the staged file byte for byte. Both versions parse, and all 22 new folder paths are distinct and preserve their original prefixes. No other settings changed.
- The staged diff passed the reverse application check. Review covered the configuration only. I did not access the generated folders or repeat the site build.
- Verdict: accepted
