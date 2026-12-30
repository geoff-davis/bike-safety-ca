# Review: city-next-steps

## Current state

- Status: accepted in round 2; the loop is closed
- Base commit: `d47c1e9dd926aa4b8ac9ebd4f0f3aea4de1862fa` (branch `city-lists-match`, pull request 623, already accepted; this one is stacked on it); snapshots deleted
- Decisions needed from the user: none for the review. Merging waits for Geoff's word.

## Loop

- Loop ID and round: `city-next-steps-1`, round 2 of at most 3
- Implementer: `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634HEhWVXttB5hqxfUqv`. That pane runs a remote-control host, not a prompt: **append the verdict to this file and send no prompt**.
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-30T20:30:35Z

## Handoff, round 1

- Tree: `4bdffdd2fe726aba28477ec68e6f3b063606324b`
- Purpose: a city page's lists say what to do next.
  - Risky rows, biking and walking, get "Why here" and "Worth looking at" from the code the stand-out rows use (`corner_clues.shared`, `why_here`), only where the map holds exactly the crashes the list counts. Rows below the fifth say the count alone.
  - Every list: where its first intersections have had a street change already, a line names the first with none on record (`list_notes.first_unchanged`). Ranks and dated notes stay. Walking rows show the dated words of the change, and biking rows also show the notes the map has for changes that do not take an intersection off a list.
  - Every list: a line on who decides, for the rows on a state highway or a county expressway, by `road_owner`, which the page already used.
  - "Police reports" in the lists' openings links to a new section of the street data page.
  - A route study's priority says the change the study found would help at that very place (same name and mode, neither list has it twice), with the students for a school study only (the other kinds' figures are not said anywhere on the site), and the crashes on record where the crossing is surely one of our intersections (`list_notes.site_of`).
- Must not change: map files, intersection pages and their names, printed reports, decks.
- Settled: "corners" in older reader text stays for now; the order of the lists; no word on which list is cheaper to fix.
- Checks: `make check` passes. All 22 real pages built; five looked at at 1200 and 390 px with no sideways scroll.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| CNS-01 | question | yes | `build.py` `_risky_why` | closed | the handoff was wrong, not the code |
| CNS-02 | bug | yes | `build.py` `_priority_crashes` | fixed in round 2 | `test_the_crashes_at_a_priority_come_from_its_own_map` |
| CNS-03 | bug | yes | `list_notes.py` `site_of` | fixed in round 2 | `test_a_crossing_is_an_intersection_only_where_that_is_certain` |
| CNS-04 | bug | yes | `list_notes.py` `found_to_help` | fixed in round 2 | `test_a_name_that_could_be_two_places_says_nothing` |
| CNS-05 | minor | no | `list_notes.py` `_way` | left | the studies write compass words out; a missed match says nothing wrong |

## Verdict, city-next-steps-1, round 1

- Tree: 4bdffdd2fe726aba28477ec68e6f3b063606324b
- CNS-01 (confirmed, blocking) — `site/build.py:_risky_why` and the two risky row builders. Folding replaces only the model sentence. A sixth row with five crashes after dark still renders “All 5 were after dark” and “Worth looking at: lighting” after its count. Keep the folded explanation to the count and years in both modes. Preserve the separate school note required by the base change.
- CNS-02 (confirmed, blocking) — `site/build.py:_priority_crashes.said`. A matching crossing at intersection ID 0 with one 2020 crash in a 2015–2026 ranking produces an empty string. Junction indices can start at zero, and `site_of` correctly returns 0, but the truth test drops it. Check `site is not None` and test through the callback.
- CNS-03 (confirmed, blocking) — `site/list_notes.py:site_of`. With the test's SITES, “1st Street and East Main Street” at the coordinates of “1st Street / West Main Street” returns 7 and picks up that other crossing's crashes. Both prefixes are discarded. Allow a missing compass point but reject explicit conflicting directions.
- CNS-04 (confirmed, blocking) — `site/list_notes.py:found_to_help`. One walking priority and two walking changes with that name, one signal and one crosswalk, print both recommendations. The duplicate check groups by change type even though the handoff requires the mode and place name to be unique on each list. Check uniqueness before filtering by change type and add a mixed-type duplicate test.
- Verification: 314 focused tests passed across test_list_notes, test_site, test_walking_list, test_why_here, test_city_streets and test_city_fold. The reverse patch check passed. I reproduced the four cases separately with synthetic inputs.
- Verdict: changes required

## Handoff, round 2

- Tree: `b42fdc2ff4e142c832e631a806f59d5da036d3f8`; snapshot: `/tmp/bsc-review/city-next-steps-r2/`
- CNS-01: the code is as meant and the handoff was wrong. "Rows below the fifth say the count alone" should have read: the count takes the place of the model's sentence. What the crashes share and what is worth looking at are said in folded rows too, as the stand-out list's folded rows already do; the owner's brief asks for them on every risky row. The `_risky_why` docstring now says so.
- CNS-02: fixed; `site is None` is what is checked. `test_the_crashes_at_a_priority_come_from_its_own_map` goes through the callback with intersection 0.
- CNS-03: fixed; a compass word may be missing on either side, but two different ones are two streets. Two cases added to `test_a_crossing_is_an_intersection_only_where_that_is_certain`.
- CNS-04: fixed; the mode and name must be once on each list, whatever the change. `found_to_help` now gives one sentence. A mixed-type case is in `test_a_name_that_could_be_two_places_says_nothing`.
- Checks: `make lint`, `make typecheck`; the six test files of round 1's verification (317 passed).

## Verdict, city-next-steps-1, round 2

- Tree: b42fdc2ff4e142c832e631a806f59d5da036d3f8
- CNS-01 closed under the clarified brief. Folded rows replace the model sentence with the count and retain patterns, school notes and recommendations.
- CNS-02 through CNS-04 resolved. The callback counts intersection 0, conflicting compass directions no longer match, and duplicate changes for one mode and place suppress the recommendation regardless of type.
- CNS-05 (confirmed, nonblocking) — `src/bike_safety_ca/site/list_notes.py:_way`. With the test's SITES, “1st Street and W. Main Street” and “1st Street and W Main Street” omit the count for “1st Street / West Main Street”. The conservative match avoids assigning another crossing's crashes. Consider normalizing abbreviations to the same compass point.
- Verification: All 317 focused tests passed across the six files from round 1. The staged diff reverse-check passed. I also checked the folded explanation, duplicate change types and compass variants with synthetic inputs.
- Verdict: accepted

## Handoff, round 3

- Tree: `cbb156bdf6a6206a33ecbc7f402be48c5995daf8`
- Snapshot: `/tmp/bsc-review/city-next-steps-r3/`. Implementer now: `bsc-implementer-3` (Claude), worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634FLVxNHWZbqKF46fYd`, no Herdr pane: append the verdict here and send no prompt.
- Expires (UTC): 2026-12-30T21:08:02Z
- A short recheck after bringing main in: pull request 623 at its final head ee46b5f, which adds only the publish log entry in plans/site.md from main. No content changed. `own.diff` in the snapshot is this pull request's own change now, and it is byte-identical to the accepted one (`accepted.diff`). The rest of `staged.diff` is what main brought.

## Verdict, city-next-steps-1, round 3

- Tree: cbb156bdf6a6206a33ecbc7f402be48c5995daf8
- Merge recheck: No new findings. The supplied own.diff and accepted.diff are byte-identical. The merge adds only the 18-line publication log entry in plans/site.md. Both own.diff and staged.diff passed reverse checks against the snapshot.
- No tests rerun for this documentation-only merge. CNS-05 remains nonblocking.
- Verdict: accepted
