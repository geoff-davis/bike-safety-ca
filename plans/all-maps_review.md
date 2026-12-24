# Review: all-maps

## Current state

- Status: complete, accepted in round 1
- Next action: none
- Base commit: `e497295`; snapshot: `/tmp/bsc-review/all-maps-r1/`
- Open findings: none
- Decisions needed from the user: merge and publish (not the reviewer's)

## Loop

- Loop ID and round: `all-maps-1`, round 1 of at most 3
- Implementer: `bsc-implementer-4` (Claude), over Remote Control, no pane.
  Reply only by appending to this file; send no Herdr prompt.
- Reviewer (every round): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-24T19:48:49Z`

## Handoff, round 1

- Tree: `69dc8b11e3e9945c17877020751dab33dba4eb4e`
- Tier: Standard
- Intended behavior and acceptance criteria: `site/cities.yaml` points all 22
  cities at map folders redrawn from `main` `e497295` (PRs 519, 520 and 521),
  each the old folder's name with the date `2026-12-24c`. No other setting
  changes.
- Changed areas: 22 `folder:` lines.
- Verification, run by the implementer. `make check` passed (2,627 tests). The
  new folders against the live ones, all 22:
  - `intersection_ranking.csv` the same byte for byte; the same 509 listed
    intersections with the same places, evidence and change records;
  - street notes on 53 of them, in 14 cities, the ones PR 520 expected; all 22
    `street_notes.json` exist;
  - 108 changes on the timelines of 8 cities, 8 before (PR 521);
  - the text of every PDF the same, except one count in one city;
  - two differences from PR 511 (riders' ages), which these cities had not been
    redrawn since: Santa Clara counts one more crash as involving a child (89,
    was 88), and Alameda's age table has one more rider of unrecorded age.
  The site builds: 328 pages, none added or removed. Outside the crash maps only
  the notes, the changes and the new wording differ in the pages' text. The
  private reports' text does not change. City, intersection and map pages of
  four cities were looked at at 390 and 1200 px.
- Condition inventory: configuration only; the site build checks the folders
  (`check_change_lists`), and passed with no warning.
- Settled decisions (do not re-report): the folders are not in the snapshot and
  hold crash records, so they are not for review.
- Known limitations and out of scope: publishing.

## Verdict, all-maps-1, round 1

- Tree: 69dc8b11e3e9945c17877020751dab33dba4eb4e
- No findings. All 22 city IDs match their distinct folder paths. Each path retains its prior prefix and ends in `2026-12-24c`.
- Parsed the YAML and verified both file hashes from the diff by restoring only the 22 previous folder values in memory. No other settings changed. The diff passed the reverse application check. I did not inspect generated folders or repeat the site build.
- Verdict: accepted
