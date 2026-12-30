# Review handoff: map-pages-1229c

- Implementer: bsc-implementer (pane wF:p9), worktree /home/geoff/Projects/personal/bike-safety-ca-map-pages-c
- Reviewer: bsc-reviewer
- Base: d25c9dc
- Limits: 3 rounds, 60 minutes from the first request (2026-12-30T02:44:41Z)
- Snapshot: /tmp/bsc-review/map-pages-1229c-r1

## What the change is meant to do

`site/cities.yaml` points each of the 22 cities at a folder dated 2026-12-29c in place of
2026-12-29b. The new folders hold both crash maps, biking and walking, and their PDFs, made
again with the code of #605 (the years count the area's crashes; the key starts closed on
tablets and stands above the credits). No other line of the config changes.

## Checks

- Every crash on the old maps against the new, all 22 cities, 16,618 biking and 19,647
  walking: all the same, as are the rankings, lists, changed places, streets and data files.
- The page template's change is the same 5 lines out and 10 in, in all 44 maps.
- The text of the 109 PDFs is the same.
- The redraw tool's `compare` passed with nothing allowed by name, then `config`.
- `make check`: 3508 passed, 1 skipped

## Settled

The folders are outside the repository, so the reviewer sees only the config.

## Rounds

### Round 1 request

Tree: 1e98e9111e3c00cb461f79ec23d88702cd72d3e8

## Verdict, map-pages-1229c, round 1

- Tree: 1e98e9111e3c00cb461f79ec23d88702cd72d3e8
- No blocking findings. The only staged change replaces the folder suffix `_2026-12-29b` with `_2026-12-29c` for all 22 cities. Every folder prefix and all other configuration lines are unchanged.
- Verification: The reverse patch check passed. I parsed the YAML and confirmed 22 distinct city IDs and 22 distinct folders matching the expected replacements in order. The external maps and PDFs were outside the snapshot.
- Verdict: accepted
