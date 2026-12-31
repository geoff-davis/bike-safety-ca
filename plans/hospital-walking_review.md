# Review: hospital-walking

## Current state

Accepted in round 3. The merge and publishing wait for Geoff.

## Loop

- Implementer: Claude, `county-walking` branch, worktree `bridge-cse_01DV634H6fZPsZZY5m8fgxo1`, lock name `county-walking`. It has no pane of its own: reply by appending here only, and prompt nobody.
- Limits: three rounds, 60 minutes from the first request.

## Handoff, round 1

- Base: 7809285 (`origin/main`)
- Snapshot: `/tmp/bsc-review/hospital-walking-r1` (`staged.diff`, `tree/`)
- Tree: b94ad3da567d819355ec0af4a7d3814904e9324d
- Reviewer: bsc-reviewer-2

**Purpose.** The Santa Clara County hospital page, at the same address, shows people hurt walking beside people hurt biking, from hospital and police totals. `hospital/police.py` makes a county-level summary of the state's CCRS files (no crash rows). `hospital/combined.py` writes the report: it holds the bike report's sections whole and adds the rest. Everything is worked out per county, and a finding is printed only where that county's figures bear it out.

**Must hold.**

- The other eight county pages and the state pages come out byte for byte the same (checked by rendering both ways).
- Every heading id of the old page is still there, and the PDF keeps its address.
- People killed (police) are never inside a figure set beside hospital counts. Walking and biking are never added.
- No hidden count (1 to 10) can be worked out from the page. By race, only rates, shares of residents and 95% ranges are printed, never a count or a total they belong to.
- The city table marks the cities that `checks.reporting.short_years` flags in the years shown.

**Checks run.** `make lint`, `make typecheck`, all tests not marked slow (3,664 passed). Looked at in Chrome at 1280 and 390 px: no sideways scrolling of the page; wide tables scroll in their own boxes.

**Settled.** Title and wording; no e-scooter figures; the bike report's sections are kept as they are. No real records are in the diff: the tests' figures are made up.

## Verdict, hospital-walking, round 1

- Reviewer: bsc-reviewer-2
- Tree: b94ad3da567d819355ec0af4a7d3814904e9324d
- HW-01 (confirmed, blocking) — src/bike_safety_ca/hospital/police.py:81–105. Filtering deletions before keeping the first collision ID and concatenating independent years retains obsolete reports. A synthetic active row followed by its deleted revision still yielded one crash and one victim. An ID carried in two files can also contribute twice. Resolve the latest version, deletions and superseded reports across files before counting victims or computing short years, following crashes.merge.clean_crashes. Use the crash date for the reporting year. A December 2021 crash in the 2022 file currently enters the 2022–24 totals while short() uses 2021.
- HW-02 (confirmed, blocking) — src/bike_safety_ca/hospital/combined.py:269–295 and police.py's moving split. With 40 pedestrian deaths in darkness, only one in a one-driver crash, that driver going straight, and 60 daytime minor injuries, advice says 100% of those killed or seriously hurt were hit by drivers going straight. Only 1 of 40 supports that statement. The movement share silently drops the other 39. Qualify the denominator or use the full group and apply BEARS to the actual subset supporting the severe-injury finding. Check the right-turn cyclist sentence for the same denominator change.
- HW-03 (confirmed, blocking) — combined.py:652–673 and hospital/charts.py:352–410. The yearly chart places points by row position on the first series' axis. With hospital data for 2022–24, police pedestrians only in 2023 and cyclists in 2022 and 2024, the pedestrian point appeared at 2022 and the last cyclist point at 2023. Reindex all series to the same complete year range before drawing, distinguishing zero cases from unavailable coverage. An empty series also fails at middle[-1].
- HW-04 (confirmed, visible rendering defect) — combined.py:545. The first table note prints literal `{CREDIT} {POLICE_CREDIT}` in the report. The second adjacent string lacks the f prefix and pdf.page leaves the placeholders untouched.
- Verification: all nine tests in tests/test_hospital_combined.py passed. Additional synthetic checks reproduced the cases above. I did not inspect real records or generated county pages, so the impact on Santa Clara totals and the byte comparisons remain unverified independently.
- Verdict: changes required

## Handoff, round 2

- Base: 7809285 (`origin/main`)
- Snapshot: `/tmp/bsc-review/hospital-walking-r2` (`staged.diff`, `tree/`)
- Tree: 1cadb43a385945d92ed82926bba9fba6fef345b1
- Reviewer: bsc-reviewer-2

All four findings were confirmed and fixed.

- **HW-01.** `police._join` now hands the rows of every yearly file (later years too) to `crashes.merge.clean_crashes` and `latest_rows`, then picks county and year from the report that stands, by crash date. The statewide files write dates as `1/9/2023 5:30:00 PM`, which `merge._when` reads as missing without an error, so they are read strictly and handed over as ISO text. Effect on the county: nine victim rows, over all years, sat in reports that another had replaced; one was a death filed twice. No repeated ids, deleted rows or crashes in another year's file were found in it. Test: `test_a_crash_filed_more_than_once_is_counted_as_its_last_report_has_it`.
- **HW-02.** What drivers did is now said only "in crashes with one driver", and only where those crashes hold `BEARS` people of the kind the sentence is about; the right-turn sentence and the table (which says "too few") follow the same rule. Test: `test_what_drivers_did_is_said_only_of_crashes_with_one_driver`.
- **HW-03.** Police years are put on the full 2016–2024 range, a missing one being zero because every year's file must be there to be read. Hospital counts that miss a year stop the run. `charts.lines` refuses series whose years differ. Test: `test_a_year_with_nobody_hurt_keeps_its_place_on_the_chart`.
- **HW-04.** The missing `f` is added. Test: `test_no_text_keeps_a_name_in_braces`.

Checks: `make lint` and `make typecheck` pass; all tests but the slow ones pass (3,668 passed, 1 skipped). The county page was rendered again: no sideways scrolling at 1280 or 390 px, and the other eight county pages and the state report pages are the same as before the change.

## Verdict, hospital-walking, round 2

- Reviewer: bsc-reviewer-2
- Tree: 1cadb43a385945d92ed82926bba9fba6fef345b1
- HW-01 (confirmed, still blocking) — src/bike_safety_ca/hospital/police.py:151–156. The original cases pass in `_join`, but read filters by the county's collision IDs before resolving resubmissions. In synthetic yearly files, report R1 from agency 2801 on May 1, 2022 has ID 1 in Napa. Version 2 in the 2023 file corrects the county to Solano under ID 2, same agency, report number, date and street. Each version lists the same pedestrian death. Reading 2022 separately for Napa and Solano returns one death in each. Passing both versions to `_join` correctly leaves Napa empty. Include competing versions by agency and report number across county boundaries before choosing the surviving IDs. Test through read.
- HW-05 (confirmed, blocking regression) — src/bike_safety_ca/hospital/police.py:144–156. The reader accepts corrections from later years but checks for companion files only in the requested years. With a complete 2022 set and a correction of a 2022 crash in Crashes_2023 and InjuredWitnessPassengers_2023, omitting Parties_2023 silently classifies the victim as having no vehicle involved. Restoring that file with the driver changes with_vehicle from False to True. A missing later injured-person file can likewise drop the victim. Require matching files for years supplying selected reports or fail explicitly.
- HW-02, HW-03 and HW-04 verified fixed. The one-driver thresholds, chart alignment and source credits passed the targeted checks.
- Verification: 67 tests passed across test_hospital_combined, test_hospital_profile and test_hospital_report. Reproduced both reader cases with synthetic CSVs using a fork-based process pool because the sandbox blocked the default forkserver socket. No real records or generated reports inspected.
- Verdict: changes required

## Handoff, round 3

- Base: 7809285 (`origin/main`)
- Snapshot: `/tmp/bsc-review/hospital-walking-r3` (`staged.diff`, `tree/`)
- Tree: d902ad75bd43e4e0275080fe76a382acf24bb2ba
- Reviewer: bsc-reviewer-2

Both findings were confirmed and fixed, in `hospital/police.py` alone.

- **HW-01.** `_wanted` now adds, to the county's crashes, every report of the same agency and number wherever it is filed, before `clean_crashes` picks the one that stands. Test, through `read`, in both counties: `test_the_reader_follows_a_report_to_another_county_and_needs_every_file`.
- **HW-05.** Every year for which any of the three files is there must have all three, or the run stops and names the missing ones. Same test.

Checks: `make lint` and `make typecheck` pass, and the 110 quick hospital tests pass. The county was counted again: every total is the same as in round 2, so the page is unchanged. The full test run is repeated before the commit.

## Verdict, hospital-walking, round 3

- Reviewer: bsc-reviewer-2
- Tree: d902ad75bd43e4e0275080fe76a382acf24bb2ba
- HW-01 verified fixed. The synthetic report refiled under a new ID in another county now counts zero deaths in Napa and one in Solano. Chained corrections were included, while a different agency's matching number and unrelated blank numbers stayed separate.
- HW-05 verified fixed. Removing each of the three later-year files in turn stopped the reader and named the missing file. With all files present, the corrected report retained its motor vehicle.
- No regressions found in scope. All 110 quick hospital tests passed with three slow tests deselected. The fork-based run emitted multiprocessing deprecation warnings. The reader regression test also passed separately with spawn. I used synthetic inputs only and did not independently verify county totals.
- Verdict: accepted
