# Review: files for the route maps' crash layers

Implementer: bsc-implementer-3. Reviewer: bsc-reviewer. Loop L1, round 1 of 3, expires 2026-12-31T03:46:04Z.
Snapshot: /tmp/bsc-review/route-map-crash-layers-r1/
Tree: d988297f7fd023a73d2d4d0401e7ec6b95130314

## What it is meant to do

The site build writes, for each city with route studies:

- `crash-map-popups-walking.json` beside the biking `crash-map-popups.json`: the same form, from the walking map, in its words ("pedestrian crash") and with links to `crash-map-walking.html`.
- `crash-map-lists.json`: only the corners on each map's stand-out and risky lists, in order, with `n` (the corner's own count), `few`, `rank` and the address of the corner's page or null. Empty arrays for a missing list or map; no file when neither map gave a pop-up file.
- Three new keys in the route maps' host-links block: `popups_by_mode`, `covers_by_mode`, `lists`. The five old keys keep their values.
`site/upload.py` shortens the addresses in all three files. The contract is in `plans/route-map-popups.md`, "Biking and walking: three files".

## Settled

- The biking file stays byte for byte as it was.
- `n` may exceed `crashes[].n` for a corner on the city line: the pop-up file counts crashes inside the city only. Documented, not a bug.
- Watched corners are not in the lists file.
- The format was agreed with walkbike-routes, whose maps pass over keys they do not know.

## Checks run

- `make check` passed (3,728 tests).
- On the site as published today, all 11 cities: the biking file identical byte for byte (build and upload copy); no "bike crash" and no link to the biking map in any walking file; every page address exists; list names equal the city pages' lists in order, and every count the city page gives equals `n`.

## Verdict, L1, round 1

- Reviewer: bsc-reviewer
- Tree: d988297f7fd023a73d2d4d0401e7ec6b95130314
- No blocking findings. Checked walking wording and link targets, list order and corner counts, missing maps and lists, host-link compatibility and upload shortening. The build writes the lists after corner pages are known and before embedding the route links.
- Verified the snapshot tree and reverse patch. All 44 focused tests passed. I did not inspect published records or rerun the live-city comparison.
- Verdict: accepted

## Round 2 of 3, loop L1

Reviewer: bsc-reviewer. Expires 2026-12-31T03:51:43Z.
Snapshot: /tmp/bsc-review/route-map-crash-layers-r2/
Tree: 763824a23b8c43a7baa70df8277efb6654b05e19

Since the accepted round 1, nothing under `src/` changed:

- `tests/test_route_popups.py`: a new test that both files name the five severities worst first.
- `plans/route-map-popups.md`: a line on that order, and the two code samples are fenced (the Markdown check stopped the commit).
- This file: blank lines around headings and lists.

Checks: `make lint`, `make typecheck` and the three test files covering the change pass; `make check` passed before round 1 and runs again before the commit.

## Verdict, L1, round 2

- Reviewer: bsc-reviewer
- Tree: 763824a23b8c43a7baa70df8277efb6654b05e19
- No blocking findings. The three source files match round 1. The new test checks all five severity labels in worst-first order for both modes, including when the input order is reversed. The documentation agrees.
- Verified the snapshot tree and reverse patch. All 45 focused tests passed.
- Verdict: accepted
