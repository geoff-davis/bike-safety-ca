# Review: signal-detail

## Current state

- Status: complete (round 2 accepted)
- Next action: none; the merge waits for the user
- Base commit: `41fa13d` (`main`); snapshot: `/tmp/bsc-review/signal-detail-r2/`
- Open findings: SD-01 to SD-03, fixed in round 2
- Decisions needed from the user: none

## Loop

- Loop ID and round: `signal-detail-1`, round 2 of at most 3
- Implementer: `bsc-violations` (Claude), a remote session with no Herdr pane, worktree `/home/geoff/Projects/personal/bike-safety-ca-signals`. **Append the verdict to this file and send no Herdr prompt**: the implementer polls the file.
- Reviewer: `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-29T22:43:22Z`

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
