# Review: signal-detail

## Current state

- Status: complete (`signal-detail-3`, round 1 accepted)
- Next action: merge, once the user's publish of `main` is done
- Base commit: `3ba1c0b` (`main`); snapshot: `/tmp/bsc-review/signal-detail-3-r1/`
- Open findings: none (loop 2's SD-04 was fixed)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `signal-detail-3`, round 1 of at most 3 (loops 1 and 2 were accepted in round 2, on earlier trees)
- Implementer: `bsc-violations` (Claude), a remote session with no Herdr pane, worktree `/home/geoff/Projects/personal/bike-safety-ca-signals`. **Append the verdict to this file and send no Herdr prompt**: the implementer polls the file.
- Reviewer: `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-30T01:40:25Z`

## Handoff, round 1

- Tree: `871d76dabf4a64f2d227e7369ceed0e61d97d988`
- Tier: Standard
- Intended behavior and acceptance criteria:
  - A corner's page says "This intersection has a traffic signal." or "This intersection has no traffic signal." under "What the crashes have in common", only where that changes what is worth looking at for a pattern the page says. Not sure: it says neither.
  - "No signal" needs the street map, an aerial picture and, where there is one, the city's own list to agree (`site/signals.py`, `settle`); ten cities whose street map lacks many signals (`no_none`) never say it.
  - What is worth looking at changes with the signal (`corner_clues.look`, `walking_look`); the lighting suggestion stays.
  - Walking pages also say "The driver was going straight: 6 of 9", only for 3 or more crashes, at least 40% of them and at least 1.25 times its share at the city's other intersections (`corner_pages._straight`). It is kept out of `well_above`'s tests, so no other pattern's wording changes.
  - A page with a signal line credits its sources (`why_here.signal_credit`).
- Changed areas and affected producers and consumers: `report/corner_clues.py`; `site/corner_pages.py`, `corner_parts.py`, `why_here.py` (`controls` also feeds the city page's lists in `site/build.py`, so their suggestions change too); `site/signals.py` (new, writes `site/signals.json`); the guide.
- Verification: `make check` before the last small change (a tolerance at exactly 1.25 times, and its test): 3464 passed, 1 skipped; lint, types and the test files that use these modules again on this tree. The corner pages of all 22 cities were written with the code on `main` and with this one and compared line by line: only the lines above, the credit, and their headings differ. Four pages looked at at 390 px, where they fit.
- Condition inventory: `tests/test_signal_detail.py`.
- Settled decisions (do not re-report): the wording of the lines and suggestions, approved by the user; the 40% and 3-crash bar, which is every pattern's; that the police field for a working traffic control is not used; that a corner the two sources differ on falls back to the general suggestion.
- Known limitations and out of scope: a signal put in or taken out after the sources' dates; the input files of `signals.py` are not committed; publishing.

## Verdict, signal-detail-1, round 1

- Tree: 871d76dabf4a64f2d227e7369ceed0e61d97d988
- SD-01 (confirmed, blocking) `site/signals.py:55–63,96–102`. With the street map clear, `settle("none", {"state":"none","source":"list"})` returns "none" without any aerial confirmation. The new test explicitly expects this. The caller also cannot distinguish an imagery-only check in a city with a list from one without a list. Require evidence of imagery for every negative and both list and imagery where a city list exists. Keep the no_none veto. Test the missing-source cases. The committed file has no negative in the ten vetoed cities, but the uncommitted inputs prevent checking individual decisions.
- SD-02 (confirmed, blocking) `report/corner_clues.py:108–113` and `site/corner_pages.py:737–745`. Three “driver going straight” and five “vehicle stopped” records give a straight tally of 3/3. Against a 50% city share the page says all three were going straight, although 3/8 is below both thresholds. The producer explicitly records stopped vehicles (`report/walking.py:76`). Count known non-straight movements in the new flag’s denominator here and citywide, preserving the old flags and their tests.
- SD-03 (confirmed, blocking) `site/why_here.py:67–72`. The credit ignores `sources.aerial`, which the snapshot says was used for every no-signal decision. Alameda has four negative entries and its credit names only OpenStreetMap. Berkeley’s credit adds the city but still omits the aerial source. Include the imagery source where used and cover cities with and without a municipal list.
- Verification: Reverse patch check passed. Of 217 focused tests, 202 passed in the sandbox. All 16 corner drawing tests passed on a Chrome rerun outside the sandbox, including the 15 initial failures. I checked the decision and tally cases with synthetic inputs.
- Verdict: changes required

## Handoff, round 2

- Tree: `7cba37172244185958dd53d69bfed0390b17ac4a`
- SD-01 fixed: `settle` gives "none" only for a second look whose source is "list and imagery", or "imagery" in a city with no list (`has_list`); the `no_none` veto stays. Tests for a list alone, a picture alone where there is a list, and nothing. The written file is unchanged: its inputs already had a picture for each.
- SD-02 fixed: a stopped or parked vehicle counts as known and not going straight, here and citywide, for `straight` alone; `left` and `turn` are as they were. Tested by the producer's labels. Two fewer pages change, and city shares move by about a point.
- SD-03 fixed: `signal_credit` names the aerial pictures where a page says there is no signal, and in every city with no list. Tested for both.
- Verification on this tree: lint and types clean; the eight test files that use these modules, 353 passed. The corner pages of all 22 cities were written and compared with `main` again: 392 of 749 change, each only by the lines named in round 1.

## Verdict, signal-detail-1, round 2

- Tree: 7cba37172244185958dd53d69bfed0390b17ac4a
- SD-01 resolved. All 36 combinations of map state, negative evidence source, city veto and list availability gave the expected decision on whether to assert no signal. None of the ten vetoed cities has a negative entry.
- SD-02 resolved. Three straight and five stopped vehicles now give 3 of 8 for straight, below the threshold. The left and turn denominators remain unchanged.
- SD-03 resolved. The credit includes Esri World Imagery for negative claims and for cities without lists, retaining applicable municipal credits.
- Verification: 108 focused tests and the reverse patch check passed. I checked the committed source metadata for all 22 cities. The original observations are outside the snapshot, so I could not independently verify each intersection.
- No blocking findings remain.
- Verdict: accepted

## Handoff, signal-detail-2, round 1

- Tree: `5343f0e4936450f6044828b33233ff225137ea5c`
- Tier: Standard
- Why again: the terms of some of the lists, and of the aerial pictures, did not clearly allow our use. The staged diff is the whole change against `main`; what follows is what differs from the tree accepted in loop 1. Loop 1's text above, on aerial pictures and ten vetoed cities, no longer describes the code.
- Intended behavior and acceptance criteria:
  - `site/signals.json` holds only what OpenStreetMap says of each corner ("signal", "near", "none") and carries the ODbL notice. `site/signal_lists.json` holds only what five cities' own lists say (Berkeley, Menlo Park, Mountain View, Oakland, San Francisco), each with its terms and credit, and nothing from OpenStreetMap. `site/signals.py` works each out alone; `why_here.controls` puts them together only as a page is written (`why_here.settle`).
  - Nothing from the lists of Concord, Cupertino, Pleasanton, San Mateo or Santa Rosa, from Caltrans or from aerial pictures is in the files or credited. Four corners are under `leave_out` and say nothing of a signal.
  - No page says "This intersection has no traffic signal." The rule stays in the code for a list marked `complete`; none is, pending a decision, and the lines and suggestions for it are kept with their tests.
  - The credit on a corner page names the city's list only where we use it, and links "OpenStreetMap contributors" and "ODbL" (`corner_pages._licensed`), for the streets credit too.
- Verification: `make check`: 3476 passed, 1 skipped; lint and types clean. The corner pages of all 22 cities were written with `main`, with the head accepted in loop 1 and with this tree, and compared: 357 of 749 differ from `main` in words (others only by the links); "has a traffic signal" 241 times (258 in loop 1), "no traffic signal" 0 (78).
- An expected value changed: `tests/test_walking_list.py` looks for the streets credit with its links, as the page now has them.
- Condition inventory: `tests/test_signal_detail.py`.
- Settled decisions (do not re-report): which lists are used and which corners are left out; that nothing says "no signal" for now while the rule stays; the wording of lines and suggestions; the straight line, unchanged since loop 1.
- Known limitations and out of scope: a signal put in or taken out after the sources' dates; the input files of `signals.py` are not committed; `site/street_signs.json`, already on `main`, has no license notice; publishing.

## Verdict, signal-detail-2, round 1

- Tree: 5343f0e4936450f6044828b33233ff225137ea5c
- No blocking findings. The generator computes the street-map and municipal results separately. I checked 749 street-map entries across 22 cities and 402 municipal entries across the five named cities. No city returns a no-signal control. All four city-specific exclusions suppress the signal. The credit links and source metadata match the revised scope.
- SD-04 (suspected, nonblocking) `site/signal_lists.json:leave_out` and `site/why_here.py:controls`. Hollenbeck Avenue / North Stelling Road / West Homestead Road is excluded in Cupertino but returns “signal” in Sunnyvale. I treated the exclusions as city-specific. If the exclusion is meant to cover the physical intersection across city pages, check the Sunnyvale entry too. The snapshot does not establish whether its page has a qualifying pattern.
- Verification: 131 focused tests passed. Both diffs passed reverse patch checks. I checked the committed files and generator logic. The raw inputs and generated city pages were outside the snapshot.
- Verdict: accepted

## Handoff, signal-detail-2, round 2

- Tree: `5de9ba8392f05e44f0062bb9aac449e89f5c1541`
- SD-04 confirmed and fixed: the Sunnyvale page did say the corner has a signal. The exclusion is of the physical intersection, so `leave_out` now has it under Sunnyvale too; no other excluded corner has a page in a second city (checked by position). The test of the files in use looks for each excluded name in every city.
- Now 240 signal lines, and 356 of 749 pages differ from `main` in words.
- Verification on this tree: lint and types clean; `tests/test_signal_detail.py`, `tests/test_why_here.py` and `tests/test_walking_list.py`, 77 passed. The full `make check` runs again before the commit.

## Verdict, signal-detail-2, round 2

- Tree: 5de9ba8392f05e44f0062bb9aac449e89f5c1541
- SD-04 resolved. The shared Hollenbeck Avenue / North Stelling Road / West Homestead Road intersection now returns no control in both Sunnyvale and Cupertino. I checked all four excluded names across 22 cities. All five matching entries suppress the signal, and no city returns a no-signal claim.
- Verification: 131 focused tests passed. Both diffs passed reverse patch checks. I verified the snapshot files and control logic. The source coordinates and generated pages were outside the snapshot.
- No blocking findings remain.
- Verdict: accepted

## Handoff, signal-detail-3, round 1

- Tree: `1f4a64d515eaa6657e0dc9a5b1fca2d5ab9da481`
- Why again: only that `main` moved. #600 and #602 were merged into it, and GitHub merged `main` into this branch twice with no conflict (`1dfa9cf`). #600 changed `docs/guide.md` too, so that file is no longer byte for byte the one accepted in loop 2, and the merge script needs an accepted tree that has it. No line of this change was edited.
- Intended behavior and acceptance criteria: as in `signal-detail-2`, on top of the new `main`; the guide has both changes' text.
- What to look at: `staged.diff` is the change against `main` now; `since-loop-2.diff` is what `main` brought (reviewed in its own pull requests). Does anything of #600 or #602 break this change, or the other way round?
- Verification on this tree: `make check`, 3502 passed, 1 skipped; lint and types clean; CI passed on `1dfa9cf`.
- Settled decisions and known limitations: as in `signal-detail-2`.

## Verdict, signal-detail-3, round 1

- Tree: 1f4a64d515eaa6657e0dc9a5b1fca2d5ab9da481
- No blocking findings. The merge preserved the accepted signal code, data and tests. The guide contains both the signal explanation and the citywide patterns section. Citywide suggestions use the general lookup without a corner control. All 22 updated city IDs match the signal data, all exclusions hold, and no control asserts the absence of a signal.
- Verification: Both reverse patch checks and 157 focused tests passed. The external map folders and generated pages were outside the snapshot.
- Verdict: accepted
