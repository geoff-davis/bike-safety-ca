# Review handoff: map-pages-1230b

- Implementer: bsc-implementer (pane wF:p9), worktree /home/geoff/Projects/personal/bike-safety-ca-map-pages-d
- Reviewer: bsc-reviewer
- Base: 6b272fe
- Limits: 3 rounds, 60 minutes from the first request (2026-12-30T18:13:38Z)
- Snapshot: /tmp/bsc-review/map-pages-1230b-r1

## What the change is meant to do

`site/cities.yaml` points each of the 22 cities at a folder dated 2026-12-30b in place of
2026-12-29c (Los Altos: 2026-12-30). The new folders hold both crash maps and their PDFs,
made again with the key of #619. No other line of the config changes.

## Checks

- Every crash on the old maps against the new, 16,618 biking and 19,647 walking: all the
  same, as are the rankings, lists, changed places and data files.
- The page template's change is the same in every city, for each of the two maps.
- The text of the 109 PDFs is the same apart from the date printed.
- The redraw tool's `compare` passed with nothing allowed by name, then `config`.
- `make check`: 3550 passed, 1 skipped

## Settled

The folders are outside the repository, so the reviewer sees only the config.

## Rounds

### Round 1 request

Tree: 40c9afd6ebbc239493b7c3e1c8d607af3aef4439

## Verdict, map-pages-1230b-1, round 1

- Tree: 40c9afd6ebbc239493b7c3e1c8d607af3aef4439
- Findings: None. The staged diff changes only the 22 city folder dates in site/cities.yaml.
- Verification: Parsed the YAML and checked all 22 distinct paths against the diff. Each retains its prefix and now ends in 2026-12-30b, including Los Altos. The reverse patch check passed. The generated maps and PDFs are outside the snapshot, so I relied on the implementer's comparisons for those artifacts.
- Verdict: accepted
