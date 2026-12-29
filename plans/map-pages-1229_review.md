# Review handoff: map-pages-1229

- Implementer: bsc-implementer (pane wF:p9), worktree /home/geoff/Projects/personal/bike-safety-ca-map-pages
- Reviewer: bsc-reviewer
- Base: 1eec627
- Limits: 3 rounds, 60 minutes from the first request (2026-12-29T19:01:12Z)
- Snapshot: /tmp/bsc-review/map-pages-1229-r1

## What the change is meant to do

`site/cities.yaml` points each of the 22 cities at a folder dated 2026-12-29 in place of
2026-12-28c. In each new folder only the bike crash map page and its printed views (`city.pdf`,
and `downtown.pdf` in the one city that has it) were made again, with the wording of #592.
Every other file is a byte-for-byte copy. No other line of the config changes.

## Checks

- The new folders against the old, all 22 cities, 16,618 crashes: every other file identical;
  the map's data identical; the same 17 lines of the page replaced by the same 20 in every city,
  the template's change in #592. The redraw tool's `compare` and `config` steps passed.
- Printed views: each has the new table heading and none of the old wording. Three are a page
  shorter, with no text lost but the old wording.
- Looked at pop-ups on three cities' new maps at 412 px and 1280 px.
- A full site build from this config, with its own checks and the private-file check: passed.
- `make check`: 3396 passed, 1 skipped

## Settled

The folders are outside the repository, so the reviewer sees only the config. Nothing is
published by this change, and its merge waits for the user.

## Rounds

### Round 1 request

Tree: 7b2b09f7aa5eb3dec437f0660b1198b2986cfd7f

## Verdict, map-pages-1229, round 1

- Tree: 7b2b09f7aa5eb3dec437f0660b1198b2986cfd7f
- No blocking findings. The parsed YAML contains 22 distinct cities and 22 unique folders. Every folder matches its previous path with only the suffix changed from `_2026-12-28c` to `_2026-12-29`. No other configuration line changed.
- Verification: The full reverse patch check passed. I checked the snapshot configuration only. The external maps and PDFs were outside the review scope.
- Verdict: accepted

### Round 2 request

Requested 2026-12-29T19:58:33Z, with 60 minutes from then. The user has asked for this pull request
to be merged. Base: 83538c7. Snapshot: /tmp/bsc-review/map-pages-1229-r2

GitHub had merged main (83538c7, #594) into the branch by request, outside the merge script, which
therefore did not accept the new head. The config change is the one accepted in round 1, unchanged.
`staged.diff` is the branch against 83538c7. Checks: CI passed on the updated commit (3a8e5fd),
`make lint` and `make typecheck` pass, and a full site build and upload copy from it passed.

Tree: ae12e9ab4b1c1f543d12a4e69fbf68c97fd958ea

## Verdict, map-pages-1229, round 2

- Tree: ae12e9ab4b1c1f543d12a4e69fbf68c97fd958ea
- No blocking findings. The diff against 83538c7 preserves the round 1 change. Apart from the review record, only the 22 folder suffixes change from `_2026-12-28c` to `_2026-12-29`.
- Verification: The full reverse patch check passed. I parsed the YAML and verified that all 22 distinct folder paths match the expected replacements in order. External maps and PDFs were outside the snapshot.
- Verdict: accepted
