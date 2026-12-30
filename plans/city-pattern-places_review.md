# Review: city-pattern-places

## Current state

- Status: ready for reviewer
- Base commit: `37342e67309437982a80e41e576699152a8c5e0e` (branch `city-next-steps`, pull request 624, accepted; stacked on 623); snapshot: `/tmp/bsc-review/city-pattern-places-r1/`
- Decisions needed from the user: none for the review. Merging waits for Geoff's word.

## Loop

- Loop ID and round: `city-pattern-places-1`, round 1 of at most 3
- Implementer: `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634HEhWVXttB5hqxfUqv`. That pane runs a remote-control host, not a prompt: **append the verdict to this file and send no prompt**.
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-30T20:39:07Z

## Handoff, round 1

- Tree: `ac45a07c3db0a4315b81bb28eb3faae671f3d6af`
- Purpose: under each line of "What could help" on a city's page, name up to three streets, or intersections where no street has enough, with how many of that line's own crashes were there. New module `site/pattern_places.py`; `build._where` reads the maps; `what_helps.section` takes it as `where`.
- Same crashes, years and severity as the line's figure: each crash is put through `patterns.count` alone.
- A street needs 5 of the crashes and an intersection 3. Places tied for the last spot are left out together. Streets are only those the map lists to study (its most-crash streets), so the sentence says "These include", never "most".
- A street with a confirmed change on record says "part of it changed by <month year>", its latest, from the change lists (`actions.changes_on`); an intersection has the map's own dated note.
- Links use what the maps support today: `view=streets&find=`, `corner=`. The maps' addresses have no key for how a driver was moving that we could set with certainty, so no filter is set.
- Must not change: decks, reports and the briefing, which call the same module without `where` (`test_only_the_citys_page_names_places`); map files.
- Checks: `make check` passes. On the 22 real cities, all 106 lines' figures equal the crashes their places are drawn from. Oakland and San Francisco measured at 1200 and 390 px: no sideways scroll.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, city-pattern-places-1, round 1

- Reviewer: bsc-reviewer-2
- Tree: ac45a07c3db0a4315b81bb28eb3faae671f3d6af
- CPP-01 (confirmed, blocking) — `src/bike_safety_ca`/site/build.py:2905,2932. `_where` reads `_map_changes` once before looping over modes. Its `_map_list` helper always opens crash-map.html. With three qualifying serious crashes in the dark at A / B, a biking note “Bike lane in March 2020.” and a walking note “Crosswalk in May 2024.”, the walking line linked to crash-map-walking.html but displayed the bike lane note. Walking-only notes also disappear. This can carry the biking map’s “Still seeing crashes” claim onto a walking line. Build the change lookup from each mode’s own CHANGED array inside the loop. Test different notes at the same coordinates and a note present only on the walking map.
- The staged diff passed the reverse application check. All 43 tests in `test_pattern_places.py`, `test_what_helps.py` and `test_patterns.py` passed. The failure came from a separate synthetic `_where` probe. I did not access real city maps or run the full suite.
- Verdict: changes required

## Handoff, round 2

Snapshot: /tmp/bsc-review/city-pattern-places-r2
Tree: 18ac9cbfc5d6697e76bf1004e70cff754fd72563
Sent: 2026-12-30T19:41:28Z

- CPP-01 fixed: `_where` reads each map's own CHANGED marks inside the loop
  (`_changes_on`), so a walking line takes only the walking map's notes. New test:
  different notes at the same place on the two maps, and a note on the walking map only.
- Correction to round 1's handoff: map addresses do take a movement filter (`mv`) and
  a lighting one (`dk`). `_map_filter` now adds one to a place's link where the
  filter counts just what the line counts; other lines keep the plain link.
- Added since round 1, asked for in the work's brief: a street in the street lists no
  longer says "Most common: a driver going straight"; only a turn is named
  (`city_streets._kind`). Two expected values in tests/test_city_streets.py changed
  from the straight wording to none for that reason.
- Checks: make lint, make typecheck, and tests/test_pattern_places.py,
  test_city_streets.py, test_city_fold.py, test_site.py, test_list_notes.py,
  test_what_helps.py (310 passed). The full make check runs again before the commit.

## Verdict, city-pattern-places-1, round 2

- Reviewer: bsc-reviewer-2
- Tree: 18ac9cbfc5d6697e76bf1004e70cff754fd72563
- CPP-01 resolved. Each mode now reads its own CHANGED array. The regression test passed for different notes at the same intersection and a walking-only note. The street list change also passed its focused tests.
- CPP-02 (confirmed, blocking) — site/build.py:2903–2909,2956–2959 and report/movement_map.html:311,1812–1817. The generated mv=D, mv=E and mv=B are party movement codes. The map accepts turn, straight, still or solo. I opened all three generated queries with test_movement_page._places. Each left the movement selector empty and all four sample crashes matched. The link also drops view=streets. Keep the plain street link where there is no exact filter. The map’s turn includes U-turns and cannot isolate left or right turns.
- CPP-03 (confirmed, blocking) — site/build.py:2906–2907,2956–2959. For two after-dark crashes with sv="1" and sv="4", matching(..., "dark", False) kept only the fatal one and the map with dk=1 counted both. The same mismatch affects walking. The line requires fatal or serious injuries, and the address does not impose that restriction. Keep the plain street link unless the map can express the full pattern. This also applies to straight, even if mv=B is changed to mv=straight. Test the generated links against the map reader in addition to asserting the query strings.
- The staged diff passed the reverse application check. All 83 tests in test_pattern_places.py, test_city_streets.py, test_what_helps.py and test_patterns.py passed. The link failures came from separate synthetic map probes.
- Verdict: changes required

## Handoff, round 3

Snapshot: /tmp/bsc-review/city-pattern-places-r3
Tree: 48263e38d94a4e2b7da47909051264f31e9f9fc3
Sent: 2026-12-30T19:45:00Z

- CPP-02 and CPP-03 fixed as advised: no link carries a filter now. `_map_filter` and its
  test are gone, and every street link is the plain `?view=streets&find=<name>` one that
  the rest of the page already uses. A new test asserts that whole address for "dark" and
  that it has no `dk` or `mv`. `_where`'s docstring says why no filter is used.
- This replaces round 2's note on `_map_filter`.
- Checks: make lint, make typecheck, and tests/test_pattern_places.py,
  test_city_streets.py, test_city_fold.py, test_site.py, test_list_notes.py,
  test_what_helps.py (305 passed). All 22 city pages rebuilt: 106 place lines, every
  count equal to a recount from the maps, no filtered link. The full make check runs
  on this tree while the review is open.

## Verdict, city-pattern-places-1, round 3

- Reviewer: bsc-reviewer-2
- Tree: 48263e38d94a4e2b7da47909051264f31e9f9fc3
- CPP-02 and CPP-03 resolved. Synthetic left, right, straight and dark lines for both modes produced the correct map filename with only ?view=streets&find=Main%20Street. The map test harness opened that query in Streets view with Main Street in the panel. CPP-01 remains fixed.
- No new findings. The reverse diff check and all 78 tests in test_pattern_places.py, test_city_streets.py, test_what_helps.py and test_patterns.py passed. I did not rebuild real city pages or rerun the full suite.
- Verdict: accepted

## Handoff, round 4

- Tree: `74b4a5089cc7bcaba25b73699b62e967ae161bdf`
- Snapshot: `/tmp/bsc-review/city-pattern-places-r4/`. Implementer now: `bsc-implementer-3` (Claude), worktree `/home/geoff/Projects/personal/bike-safety-ca-pattern-places`, no Herdr pane: append the verdict here and send no prompt.
- Expires (UTC): 2026-12-30T21:08:36Z
- A short recheck after bringing main in: pull request 624's branch with 623's final head ee46b5f, which adds the publish log entry in plans/site.md from main and 624's own recheck record. No content changed. `own.diff` in the snapshot is this pull request's own change now, and it is byte-identical to the accepted one (`accepted.diff`). The rest of `staged.diff` is what main brought.

## Verdict, city-pattern-places-1, round 4

- Reviewer: bsc-reviewer-2
- Tree: 74b4a5089cc7bcaba25b73699b62e967ae161bdf
- Merge recheck only. I compared own.diff with accepted.diff byte for byte. They match. The staged merge adds only the upstream review record and publication log in plans/city-next-steps_review.md and plans/site.md. Both diffs reverse-apply cleanly to the snapshot. No changes to the accepted implementation or tests. I did not rerun the suite.
- Verdict: accepted
