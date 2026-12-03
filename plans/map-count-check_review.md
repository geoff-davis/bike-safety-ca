# Review: map-count-check

## Current state

- Status: complete (accepted, round 1)
- Next action: none (moved onto main at `611a4f6` with no conflict; the change itself is unaltered)
- Base commit: `f9de647`; snapshot: `/tmp/bsc-review/map-count-check-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-count-check-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-map-count-check`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-03T20:24:21Z` (sent `2026-12-03T19:24:21Z`)

## Handoff, round 1

- Tier: Small
- Why: on 2 December the four cities' crash maps were rebuilt with
  `report map` without `--processed` and `--crashes`, so each held the
  default area's crashes under its own city's name. The command did not
  fail, the site built, and the maps were published.
- Intended behavior and acceptance criteria:
  - `map_count(text)` reads the crash map page's table of crashes
    (`const DATA=[...]`) and returns how many rows are marked as in the
    city (`la`); None when there is no such table, it cannot be parsed, or
    it is not a list.
  - `map_matches(city, text)` returns a problem when that count differs
    from the city's summary count (`glance(city).cyclist`) by more than
    ten crashes or a twentieth of the summary's count, whichever is more,
    or when the map has none of the city's crashes and the summary has
    some. It returns None when the page has no readable table or the city
    has no summary.
  - `check` reports the problem for every city whose
    `<city>/crash-map.html` is in the built site, so `build` raises.
- Changed areas and affected consumers:
  `src/bike_safety_ca/site/build.py` (`MAP_DATA`, `MAP_SLACK`,
  `map_count`, `map_matches`, `check`), `tests/test_site.py`,
  `tests/test_report.py` (the page made by `movement.build` is read by
  `map_count`, so a change to the page that breaks the reading fails a
  test), `docs/guide.md`.
- Verification (run by bsc-implementer):
  - `make check`: 782 passed, lint and mypy clean.
  - On the real maps (not in the snapshot; counts only): the three wrong
    maps with large differences are reported (398 against 484, 130 against
    479, 0 against 5,718) and the four corrected maps pass (differences of
    0, 5, 8 and 3). The real site builds with the check.
- Settled decisions (do not re-report):
  - The allowance is deliberate: the map holds crashes recorded just
    outside the outline at an intersection inside it, which the summary
    leaves out. A wrong map within the allowance is not caught; one of the
    four wrong maps (170 against 166) would have passed. The guide says so.
  - A page with no readable table is not judged, so maps from another
    source and the made-up pages in other tests still build.
- Known limitations and out of scope: the map page does not record which
  tables it was built from; that would be the exact check and needs the
  report command changed and every map rebuilt.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Reviewer verdict, round 1

- Verdict: **accepted, round 1**.
- Findings: none. Reviewed extraction of the generated DATA array, the city flag and summary producers, the inclusive absolute/relative allowance, the zero-map exception and integration into the build's checks. Both producers use located cyclist-crash records; the deliberate allowance and unreadable-table behavior are preserved.
- Validation: snapshot `tests/test_site.py` and `tests/test_report.py`: **77 passed**, including the generated-map parser check and both tolerance boundaries, zero-city mismatch, malformed/missing tables and absent-summary behavior.
- Review confined to `/tmp/bsc-review/map-count-check-r1/` and this handoff; no real records or generated site outputs inspected. Real-map counts remain the implementer's reported verification.
- Acceptance does not authorize a commit, push, merge or deployment.
