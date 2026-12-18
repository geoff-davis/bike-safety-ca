# Review: screening

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `1ba9f251b52c52ddb9fb94ab16f724f6097b9eb0`; snapshot: `/tmp/bsc-review/screening-1-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `screening-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-screen`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-14T18:20Z`

## Handoff, round 1

- Tree: `85ecc4f62e6b220ab75c8d1785575e85810bdfec`
- Tier: Standard
- Intended behavior and acceptance criteria: two new sections in the city action
  report (the staff report, `city_report.body`), from two new facts lists, both
  asked for by Geoff on 2026-12-14 after trying road-network screening ideas:
  1. `crash_kinds` / "Corners where one kind of crash stands out": the Highway
     Safety Manual's excess-proportion screen. Per corner in the city (or on its
     line, as `ranking._in_city`), the crash map's crashes in the ranking's years
     at that corner, each by its conflict (`movement.conflict`, the vocabulary
     the patterns section uses). A corner with >= 4 crashes with a conflict is
     tested for each conflict with >= 3 there: binomial upper tail against the
     share at the city's other corners (the corner left out of its baseline;
     a floor of 0.5 / others' total where the kind is seen nowhere else).
     Benjamini-Hochberg at 10% over every (corner, kind) pair at a tested corner.
     At most one kind per corner, strongest first, at most 10 corners. Each
     entry says whether the report lists the corner, and whether a crash there
     is beyond the city line (so its map link opens with the margin, as the
     riskiest-corners list does).
  2. `streets_to_study` / "Streets to study": the first five rows of the
     corridor model's city table (`checks.corridors --out <city folder>/corridors`,
     `corridor_forecast_cyclists_city.csv`), with length, recorded crashes, the
     model's estimate and its part between corners. Empty when the table is
     missing. The table's tidied names ("Mary") are written out from the
     ranking's streets ("Mary Avenue"), compass prefixes dropped first.
  Every figure goes through `Numbers` with a unit, as the rest of the facts do.
- Changed areas: `actions/facts.py` (constants, `excess_kinds`, `crash_kinds`,
  `streets_to_study`, `_full_name`, `facts()` output keys, module docstring),
  `site/city_report.py` (`_kinds`, `_street_list`, placed after `_risk` in
  `body`), `docs/guide.md` (how to write the street table for a city),
  `tests/test_actions.py` (four tests). The briefing and the residents' report
  are not changed.
- Pattern inventory: the new lists follow `modelled_risk` (facts) and `_risk`
  (page): ids `kind.N` / `street.N`, `listed` / `entry`, `crash_link(..., place=)`.
- Verification: `make check` | staged tree above | 1907 passed, lint and mypy clean | none skipped beyond `@slow` | bsc-implementer-5.
  Also built the facts for the ten real report cities from their output
  folders and read Sunnyvale's two sections as text (counts only; nothing from
  the records is in the snapshot).
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | corner below 4 crashes not tested, still in baseline | test_excess_kinds_finds_a_kind_that_stands_out | caught | 3/39 baseline |
  | city's usual mix flags nothing | same | caught | |
  | flagged corner in report, listed flag | test_crash_kinds_and_streets_to_study_in_the_report | caught | |
  | no street table: no section | same | caught | |
  | tidied street name written out | same | caught | "Main" -> "Main Street" |
  | all crashes one kind reads "all N" | test_crash_kind_at_every_crash_reads_as_all | caught | |

- Settled decisions (do not re-report): thresholds (4 crashes, 3 of a kind,
  10% FDR) and the conflict vocabulary; the sections go in the staff report only
  for now; the street table is produced by a separate step per city (documented
  in the guide), not by the site build.
- Known limitations and out of scope: the street table's "past crashes" covers
  the check's own years (the config's), which match the ranking's for these
  cities but are not read from it; the briefing and residents' report do not
  carry the new sections yet.

## Verdict, screening-1, round 1

- SCR-01 (confirmed, blocking) at `src/bike_safety_ca/actions/facts.py:1495–1505`. Counting only locally observed kinds shrinks the Benjamini-Hochberg denominator. With tallies `{1: list("AAAA"), 2: list("AAB"), 3: list("BBA"), 4: list("AB")}`, only corner 1 qualifies. Its other-corner share for A is 4/8, giving p = 0.0625. The code flags it at 0.10. With both city kinds at that eligible corner, the first cutoff is 0.05 and B has zero occurrences, so neither should pass. Count every city kind at every eligible corner, including absent kinds, while retaining the minimum of three for candidates.
- SCR-02 (confirmed, blocking) at `src/bike_safety_ca/actions/facts.py:1533–1545`. The new screen joins by intersection number alone outside the stand-out list checked by `candidates`. In the synthetic town, I gave unlisted site 7 four right-turn crashes, updated its ranking count to four, set all other conflicts to straight and moved map site 7 from latitude 37.04 to 37.05. The report attributed all four to Pine Street / Oak Street over a kilometre away. Validate the map site against the ranked coordinates using the existing SITE_M check for every contributing site, including those used only in the baseline.
- SCR-03 (confirmed, blocking) at `src/bike_safety_ca/site/city_report.py:1442–1456` and `src/bike_safety_ca/actions/facts.py:1580–1619`. With two corner crashes and one between corners, `score_corridors` returned “past crashes” for both methods. Its `forecast_table` still produced a report claiming a fitted estimate from length and car crashes. Either component can fall back independently (`model/corridors.py:138–160`). Use the cyclists’ row of `corridor_forecast_methods.csv` to distinguish counts from estimates, or use wording valid for both when the method is unknown. Check partial and full fallback.
- 148 selected tests passed. Three browser or print tests were excluded. I reproduced the findings separately with synthetic inputs.
- Verdict: changes required

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/screening-1-r2/`; Tree: `6f4f5fc45c3f2bdff3cac07a2f162edf157640bc` (staged with the handoff file at its round 1 state)
- SCR-01 fixed: `excess_kinds` adds every kind the city has (`len(city)`) to the pair count at each tested corner. Test `test_excess_kinds_counts_every_city_kind_at_a_tested_corner` (your example). On the ten real cities this cuts the flagged corners to SF 5, Berkeley 1, Mountain View 1, others none.
- SCR-02 fixed: `crash_kinds` checks each contributing map intersection against its ranked corner with `SITE_M` (via `map_sites`), the same error `candidates` raises. Test `test_crash_kinds_refuse_a_map_from_another_build` (your moved site 7). All ten real cities pass the check.
- SCR-03 fixed: new `streets_method(city)` reads the all-cyclists row of `corridor_forecast_methods.csv` into `streets_method` in the facts; the page says "estimates" only when both parts were fitted, else "gives" and names the part(s) that are recorded counts, or says the method was not given when the file is missing. Parametrized test `test_streets_to_study_say_when_the_model_fell_back` (full, partial, both fallback, no file). Real cities: Menlo Park and San Mateo fall back between corners.
- Checks: `make lint`, `make typecheck` clean; `pytest tests/test_actions.py -k "kinds or streets_to_study or reads_as_all"`: 9 passed. Full `make check` runs again before commit.

## Verdict, screening-1, round 2

- SCR-01 and SCR-02 resolved. The four-corner example now returns no flags and the moved site 7 raises the expected map mismatch error.
- SCR-03 remains open (confirmed, blocking) at `src/bike_safety_ca/actions/facts.py:1596–1608` and `src/bike_safety_ca/site/city_report.py:1460–1478`. The report identifies recorded counts but says every fallback means too few crashes. With 125 between-corner crashes (minimum 100), I simulated `fit_between` raising `RuntimeError("did not converge")` through `score_corridors` and wrote its table and methods row. The recorded reason was “between corners: fit failed: did not converge”, yet the report said there were too few crashes between corners. Nonfinite fits also fall back (`model/corridors.py:148–160`). Say which parts use recorded counts without guessing why. When both parts are recorded counts, avoid describing the ordering as where the model “expects the most” crashes. Cover a failed fit with enough crashes.
- 154 selected tests passed, with three browser or print tests excluded. I reproduced the remaining issue separately using synthetic inputs.
- Verdict: changes required

## Handoff, round 3

- Snapshot: `/tmp/bsc-review/screening-1-r3/`; Tree: `30c3cc7cdc3176f3497a3e00b934262a07eeadb5`
- SCR-03 fixed: the page no longer gives a reason for a fallback. It names the part(s) whose figures are recorded counts ("Its figures between corners are the bike crashes recorded there, not a fitted estimate."; both parts joined with "and"), says "gives" rather than "estimates", and the docstring says a fallback can be too few crashes or a failed fit. Test `test_streets_to_study_say_when_the_model_fell_back` updated for the wording (partial, both, none fitted, no file).
- Checks: `make lint`, `make typecheck` clean; `pytest tests/test_actions.py -k "kinds or streets_to_study or reads_as_all"`: 9 passed. Full `make check` passed on the round 2 code plus this wording (1913 passed) and runs again before commit.

## Verdict, screening-1, round 3

- SCR-03 remains open (confirmed, blocking) at `src/bike_safety_ca/site/city_report.py:1474–1479`. The unsupported reason for fallback is fixed. The next sentence still says “These streets are where it expects the most bike crashes in the city” even when both components use only past crashes. I reproduced this in the staff report with two corner crashes and one between corners, and again with 125 between corners and a simulated failed fit. Both methods were “past crashes” in both runs. The ordering is entirely historical. Use “These streets had the most recorded bike crashes in the city” for full fallback or simply “The table lists these streets first” across methods. Check the whole paragraph for the forecast claim.
- SCR-01 and SCR-02 remain resolved. 154 selected tests passed, with three browser or print tests excluded.
- Round 3 ends screening-1. A new loop requires Geoff’s go-ahead.
- Verdict: changes required

## Loop screening-2 (Geoff's standing yes for new report-review loops), round 1

- Implementer: bsc-implementer-5 (pane wF:p9). Reviewer: bsc-reviewer. Limits: 3 rounds, 60 minutes from sending.
- Snapshot: `/tmp/bsc-review/screening-2-r1/`; Tree: `d681b974b0d067a511a32c4805b45155fa8d5472`; base origin/main 1ba9f25.
- Purpose unchanged from screening-1. Addresses the open SCR-03 finding: the "Streets to study" paragraph's lead sentence now depends on the fit. Both parts fitted: "These streets are where it expects the most bike crashes in the city". Both parts recorded counts: "These streets had the most recorded bike crashes in the city". One part fitted, or no methods file: "The list puts first the streets with the highest of these figures". The rest of the paragraph and the rows make no forecast claim ("gives", not "estimates", when not fully fitted).
- Test `test_streets_to_study_say_when_the_model_fell_back` checks each lead and that "expects" appears in the section only when both parts were fitted.
- Checks: full `make check` passed (1913 tests).

## Verdict, screening-2, round 1

- Tree: `d681b974b0d067a511a32c4805b45155fa8d5472`
- SCR-03 resolved. The rendered staff report describes recorded-only rankings as historical in both the low-count case and the simulated failed fit with 125 between-corner crashes. Both partial fallback combinations and missing methods avoid forecast claims. Only a fully fitted model gets forecast wording.
- SCR-01 and SCR-02 remain resolved. All 154 selected tests passed, with three browser or print tests excluded. No blocking findings remain.
- Verdict: accepted
