# Review: citywide-patterns

## Current state

- Status: complete (round 2 accepted)
- Next action: none; the merge waits for the user
- Base commit: `110aa69` (`corner-violations`, PR 599, being merged, with `main` merged in); snapshot: `/tmp/bsc-review/citywide-patterns-r2/`
- Open findings: none (CP-01 to CP-06 fixed in round 2)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `citywide-patterns-1`, round 2 of at most 3
- Implementer: `bsc-violations` (Claude), a remote session with no Herdr pane, worktree `/home/geoff/Projects/personal/bike-safety-ca-citywide`. **Append the verdict to this file and send no Herdr prompt**: the implementer polls the file.
- Reviewer: `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-29T22:10:44Z`

## Handoff, round 1

- Tree: `f944d44b726c59ece771e9aaa6190789032d0697`
- Tier: Standard
- Intended behavior and acceptance criteria:
  - Every city page gets "Patterns across the city": at most three lines each for biking and walking, only for a share clearly higher than in a typical city (the median of the other site cities), with what is worth looking at, and one line for bike crashes with no driver. A city where nothing stands out says so.
  - Rule (`site/patterns.py`): 10 or more crashes with the pattern, one-sided binomial p < 0.001 against the typical share, at least 5 points and 1.25 times it; shares on 20 or more crashes; typical over 5 or more cities.
  - City reports (local builds only) get the full table, all and serious crashes, with fault, hit-and-runs and the top violations, and drivers of 65 or more where at least 75% of driver ages are on record.
  - No claim about signals, and nothing that identifies a person: `site/city_totals.json` holds counts only.
- Changed areas and affected producers and consumers: `site/patterns.py` (new), `checks/city_totals.py` (new, writes `site/city_totals.json`), `site/build.py` (`city_patterns`, `city_page`, `city_report_page`), `site/city_report.py` (`body`), `style.css`, the guide.
- Verification: `make check` on the staged tree: 3458 passed, 1 skipped, lint and types clean. A full local build of the 22 cities with reports: every city page has the section and the 10 reports have the table; two sections and a report's table looked at at 390 px, where they fit.
- Condition inventory: `tests/test_patterns.py`, `tests/test_city_totals.py` (each threshold on both sides, both maps' ways of recording a movement, crashes outside the city or its years, duplicates, missing ages, crashes at other hours).
- Settled decisions (do not re-report): the thresholds; treating the typical share as fixed in the test; leaving out pedestrians' violations and, in bike crashes, "not yielding to a pedestrian"; hit-and-runs and ages counted from the crash tables, so their totals differ a little from the maps'; the officer's-judgment and wrong-side cautions; a city's shares are never ranked.
- Known limitations and out of scope: car-door lines show once the biking maps are remade; publishing; remaking maps or reports.

## Verdict, citywide-patterns-1, round 1

- Tree: f944d44b726c59ece771e9aaa6190789032d0697
- CP-01 (confirmed, blocking) `site/patterns.py:160`. With 250 of 1,000 here and 200 of 1,000 in each of five peers, the binomial tail is 0.00006883 and both inclusive effect thresholds are met. `said` returns nothing because 0.25 minus 0.20 rounds below 0.05. Use exact or tolerance-aware comparisons for both inclusive boundaries and test this case.
- CP-02 (confirmed, blocking) `site/patterns.py:81–87,135`. The walking producer (`report/walking.py:71–76`) uses “vehicle stopped” for a known movement. The driver-prefix check drops it. In a probe with 20 left turns and 20 stopped drivers the walking share was 100% instead of 50%. Include known stopped movements in the denominator and test the producer's labels.
- CP-03 (confirmed, blocking) `site/patterns.py:97,117–136,172–173,219–223,270–273`. The public wording changes the population counted. For example, 20 known left turns and 80 solo bike crashes give “100% of bike crashes” even though only 20% involved a turning driver. The dark count also skips solo crashes with known lighting. State the eligible subsets explicitly or align the counts with the claims. Also, `sv` records the worst injury to anyone (`report/codes.py:121`). A seriously injured driver with a mildly injured cyclist cannot support “seriously hurt a cyclist.” Use the guide’s “someone” wording for both modes.
- CP-04 (confirmed, blocking) `site/patterns.py:108–117,239–245`. An empty party list counts as no driver, while a cyclist hitting an unattended parked car with no driver at fault does not. The map producer permits missing parties (`report/movement.py:622–626`). Separate unknown involvement from recorded absence and use a consistent driver definition for the standalone share. Test both cases.
- CP-05 (confirmed, blocking) `checks/city_totals.py:74–75` and `site/patterns.py:older`. Missing comparison bands are silently dropped from the benchmark alone. With one younger morning driver and 19 older evening drivers, and only a morning comparison, the probe returned 19/20 versus 0% at “the same hours.” Use matched bands on both sides with the minimum count reapplied, or suppress comparisons without coverage.
- CP-06 (confirmed, blocking) `site/patterns.py:198–206,223`. A qualifying driver unsafe-speed violation produces a line ending at the typical percentage, with no suggestion of what to examine. Tuple keys absent from LOOK have no fallback. Provide guidance for every eligible key and test the rendered lines for both modes.
- Verification: All 23 tests in test_patterns.py and test_city_totals.py passed. The reverse patch check passed. I used synthetic probes and inspected the snapshot producers and renderers. I did not rebuild from real records.
- Verdict: changes required

## Handoff, round 2

- Tree: `95bdaa6f56ffb429e550d9bfacf1cec6ef3adb84`
- CP-01: both bounds allow for rounding (`ROUND`); 250 of 1,000 against 200 is tested.
- CP-02: "vehicle stopped", "vehicle parked" and every other stated movement count in the denominator; tested with the producer's own labels.
- CP-03: turning and going straight are said "of ... crashes with a driver", and the note under the lines says those shares are of crashes with one driver and one other person where the report says; the dark is counted over every crash with the light on record, with a driver or not; "seriously hurt someone" in both modes.
- CP-04: `has["no driver"]` over the crashes with any party on record, by the same definition of a driver as everywhere else (a parked car counts only when at fault). Both cases tested.
- CP-05: only drivers at hours with 20 or more other drivers are compared (`matched`), on both sides; the 20 minimum applies to them, and the 75% rule to all drivers' ages.
- CP-06: every violation has something to look at (`VIOLATIONS`, with `LOOK` for the wording by mode); a test renders every key in both modes.
- Verification: `make lint`, `make typecheck`, `tests/test_patterns.py` and `tests/test_city_totals.py` (26 passed). The 22 cities' lines listed again: the same 37 lines, four walking shares 1 or 2 points lower.

## Verdict, citywide-patterns-1, round 2

- Tree: 95bdaa6f56ffb429e550d9bfacf1cec6ef3adb84
- CP-01 through CP-06 resolved. The exact five-point boundary qualifies, stopped vehicles count toward known walking movements, and the wording distinguishes the movement sample from the severity of the crash. Lighting includes crashes without drivers. Missing parties no longer count as evidence of no driver. The age comparison uses matched hours on both sides, and every eligible violation has guidance.
- Verification: All 26 focused tests and the reverse patch check passed. Synthetic probes reproduced the corrected 50% walking share and confirmed that only one of 20 drivers matched in the missing-evening case, suppressing that comparison. The aggregate age counts were internally consistent for both modes in all 22 cities. I did not rebuild from real records.
- No blocking findings remain.
- Verdict: accepted
