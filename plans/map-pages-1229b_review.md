# Review handoff: map-pages-1229b

- Implementer: bsc-implementer (pane wF:p9), worktree /home/geoff/Projects/personal/bike-safety-ca-map-pages-b
- Reviewer: bsc-reviewer
- Base: 41fa13d
- Limits: 3 rounds, 60 minutes from the first request (2026-12-29T21:58:06Z)
- Snapshot: /tmp/bsc-review/map-pages-1229b-r1

## What the change is meant to do

`site/cities.yaml` points each of the 22 cities at a folder dated 2026-12-29b in place of
2026-12-29. The new folders hold both crash maps, biking and walking, and their PDFs, made again
with the code of #597 (years), #598 (filter button) and #599 (a cause of its own for a car door).
No other line of the config changes.

## Checks

- Every crash on the old maps against the new, all 22 cities, 16,618 biking and 19,647 walking:
  only the cause differs, on 763 biking and 21 walking crashes, always to "Opening a door into
  traffic" (#599). Rankings, lists, changed places and streets are identical. The cause tables
  differ only in the door row and the rows those crashes left, with the same totals.
- The page template's changes are the same in every city, for each of the two maps.
- The redraw tool's `compare` passed with those 66 differences allowed by name, then `config`.
- `make check`: 3435 passed, 1 skipped

## Settled

The folders are outside the repository, so the reviewer sees only the config. Nothing is
published by this change, and its merge waits for the user.

## Rounds

### Round 1 request

Tree: d0088196f646cd206638ed672e5b35236ed0b0ba

## Verdict, map-pages-1229b, round 1

- Tree: d0088196f646cd206638ed672e5b35236ed0b0ba
- No blocking findings. The parsed YAML contains 22 distinct city IDs and 22 distinct folders. Each folder keeps its previous path with only the suffix changing from `_2026-12-29` to `_2026-12-29b`. No other configuration lines changed.
- Verification: The full reverse patch check passed. The external maps and PDFs were outside the snapshot and were not independently checked.
- Verdict: accepted
