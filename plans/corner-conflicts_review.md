# Review: corner-conflicts

## Loop

- Loop ID and round: `corner-conflicts-1` (named `corner-patterns-1` in round 1,
  which clashed with #78's record of that name), round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-corner-patterns`
- Reviewer: `bsc-reviewer` (Codex)
- Base commit: `af613f3`; snapshot: `/tmp/bsc-review/corner-conflicts-r2/`
- Expires (UTC): `2026-12-06T16:39:54Z`

## Handoff, round 1

- Tier: Small
- Intended behavior: Geoff saw corners with unusually many crashes whose
  shared pattern counted very few crashes ("2 of 37"). Cause: `shared`
  grouped by the full pattern (cyclist movement, other party, its movement,
  and one of four relative directions). Reported directions are coarse, so
  one conflict (a car turning right across a cyclist) split between "same
  direction" and "from the cyclist's left" at a corner on an angle, and crashes
  with no other party were never a shared pattern, though at some corners they
  are the largest group (falls, e.g. on rail tracks). Geoff approved the fix.
- Change: new `movement.conflict(pattern)`, coarser than the pattern:
  - the other party and its movement, without which way a turning party came;
  - going straight keeps the way it came, as same direction, opposite
    direction or "crossing" (left and right merged): different crashes;
  - the cyclist's movement is named only when not going straight;
  - no other party is a conflict of its own (`ALONE_SHARED`);
  - empty (nothing to share) for several other parties or a movement not
    stated.
  `shared` counts conflicts instead of patterns; ties still go to the first by
  name. Each crash's own pattern (`pk`), the map's pattern filter and the
  crash pop-ups are unchanged. Wording in the guide, a map comment and a site
  docstring follows.
- Changed expected values, with the reason:
  - `shared(rows, 7)` and the page/pop-up expectations name the conflict
    "car or truck right turn" instead of the full HOOK pattern: the new key.
  - `shared(rows, 5)` (two crashes of a cyclist alone) was `None` and is now
    `[2, 2, ALONE_SHARED]`: such crashes are now something a corner shares,
    which is the point of the change.
  - `shared(rows, 9)` tie: still the first by name, now of the conflicts.
- Verification:
  - `make check` | worktree | 1045 passed | slow deselected | bsc-implementer
  - New test of conflicts (made-up patterns): split directions merge, going
    straight keeps same/opposite/crossing, cyclist direction not stated, no
    direction part, several parties, movement not stated.
  - A real city's map rebuilt to a scratch folder (not shared): about half of
    its listed corners show a shared conflict, and the counts rise from 2 or 3
    to about a quarter to a half of a corner's crashes at the corners checked.
- Settled: the site sentence keeps "share a pattern: <conflict>"; the model
  doc's past analysis of repeated patterns (section 12) is about full patterns
  and is left as it is.

## Review, round 1 of 3

Loop `corner-patterns-1`, snapshot on base `af613f3`. **Round 1 verdict — Changes required.**

- **CP-001 — Blocking, confirmed.** `src/bike_safety_ca/report/movement.py:649–651`. An unstated cyclist movement gets the same conflict key as a cyclist going straight, although the handoff excludes crashes with an unstated movement. I generated two patterns through `movement.pattern`: a right-turning car with a cyclist going straight and a right-turning car with the cyclist's movement unstated. The corner summary publishes `2 of 2` for “car or truck right turn,” even though only one crash establishes the straight-cyclist case. Two crashes with the cyclist movement unstated also produce the summary. I confirmed both results in the map payload and the city's reader. Exclude unstated cyclist movements from the multi-party conflict count under the handoff rule. The separate no-other-party group can still count crashes with no other party.

All 325 tests in `tests/test_movement_page.py`, `tests/test_site.py` and `tests/test_report.py` passed from the snapshot. A synthetic check also confirmed that known turning conflicts merge across reported approaches. The staged handoff replaces an earlier task's accepted review under the same filename and loop ID. Preserve the earlier acceptance in the review history.

## Handoff, round 2

- CP-001 fixed: a cyclist movement not stated gives no conflict (empty), as
  an other party's movement not stated does; crashes with no other party
  still form their own group whatever the cyclist's movement. Docstring
  updated. New assertions: `conflict("cyclist not stated; car or truck right
  turn, same direction") == ""` (the string `movement.pattern` writes for
  such a crash, checked), and a hook plus such a crash at one corner share
  nothing (`None`).
- Review history: `plans/corner-patterns_review.md` is restored to #78's
  accepted record, unchanged; this loop's record moved here, with round 1
  kept above.
- Verification: `make check` | worktree | 1045 passed | slow deselected | bsc-implementer

## Review, round 2 of 3

Loop `corner-conflicts-1`. **Round 2 verdict — Accepted.**

- **CP-001 — Resolved.** Synthetic patterns generated through `movement.pattern` no longer let crashes with unstated movements contribute to the multi-party conflict count. The generated map and the city reader still count those crashes in the denominator. Known turning conflicts still merge across approaches, and solo crashes still group when the cyclist's movement is unstated.

The staged tree preserves the earlier accepted review in `plans/corner-patterns_review.md`, and the new handoff retains this change's round 1 decision. All 325 targeted tests in `tests/test_movement_page.py`, `tests/test_site.py` and `tests/test_report.py` passed. A synthetic sweep of 36,195 generated patterns matched the grouping rules. No new findings.
