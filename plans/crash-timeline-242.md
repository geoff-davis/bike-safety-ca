# Per-intersection crash timeline (#242): design note

The timeline (sections 1 and 2) is being built; street changes and the rate
test (sections 3 and 4) are on hold. This note records what the issue asks
for, what the code already has, and what the exploration found.

## Decided (2026-12-09)

- The aim behind the issue is to see whether changes in street design affect
  crash rates.
- Build now: the timeline with reporting and COVID marks and no claim
  (sections 1 and 2 below), for **stand-out and high-risk corners** (the top
  of each city's ranking), not stand-out corners alone.
- Change detection (street changes and the rate test) is on hold. The exploration under "Findings" showed it cannot
  work at single corners, can work pooled in San Francisco, and needs a
  reliable list of street changes, which is the hard part.

## What the issue asks for

- A timeline of the recorded bike crashes at one intersection, so a reader
  sees when they happened, not only how many.
- Known reporting changes marked on it: a department that stopped or changed
  filing, the change of source from TIMS to CCRS, a change in what gets
  reported.
- Where reporting is steady and there are enough crashes, perhaps a test for
  a change in the crash rate around a known street change. First case: Jardin
  Drive at Casita Way in Los Altos (redesigned in 2023 and again in 2024).

## What exists

- **Stand-out corners.** `model/crash_history.py:unusual` marks a corner with
  at least `UNUSUAL_CRASHES` (2) recorded crashes and at least
  `UNUSUAL_CHANCE` (0.90) chance that its rate is above its background.
- **Reporting changes.** `checks/reporting.py:city_drops` finds lasting falls
  (`level_step`) and recent stops (`recent_stop`) in a department's injury
  crash reports in a city, and `drop_notes` words them for the city pages.
  Both are city-wide.
- **Source.** Every record carries `source` (`tims` or `ccrs`). There is no
  clean switch date: CCRS fills small gaps in every year and makes up most
  of the latest months, where TIMS is still partial (see "Findings").
- **Background model.** `fit_street_model`'s per-site table has `observed`,
  `predicted` and `prior_shape`, the pieces an Empirical Bayes before/after
  test needs.
- **The crash map** already has each crash's date and its stand-out list.

## Proposed shape

### 1. The timeline itself (no claims)

A strip of dots on a time axis, one per crash, coloured by severity as the
map colours them. It claims nothing, so it is honest at any count.

- Shown for stand-out corners and high-risk corners (the top of the city's
  ranking). A crash-count threshold of its own (say 5) is a later choice; two
  dots make a thin picture but not a wrong one.
- The axis spans the city's whole record period, not the corner's first to
  last crash, so empty years read as empty.
- Shaded at the end where the records stop and where the last year is
  unfinished (reports come in late: `last_year_ends`).
- Lives in the crash map's corner panel, opened from a stand-out or ranked
  corner.
  It needs no new data on the page beyond what the map has.

### 2. Marks for reporting changes

- **Department drops and stops.** Marked at a corner only when the department
  named in `city_drops` filed at least one crash at that corner; otherwise the
  city-wide note stands alone. The mark uses `from_year` for a step and the
  start of the judged year for a recent stop, worded as "by", since the
  change came by then, perhaps earlier (as `drop_notes` says).
- **Source.** Not a switch date: shade the latest months, where most records
  are from CCRS and are still provisional, read from `source`.
- **COVID.** Every city fell about a third in 2020–21. Shade those years on
  every timeline.
- **Dips that recover.** `city_drops` finds lasting falls and recent stops,
  not a year or two of low counts that comes back (Los Altos 2023–24, Santa
  Clara 2021, Santa Rosa 2021). A timeline needs a city-wide check for each
  year as well, marking years far below the city's usual count.
- **Change in what gets reported.** No data source yet. Leave room for a
  per-city config list of dated notes, the same list as street changes below.

### 3. Street changes (config, never guessed)

A per-city config list, e.g.

```yaml
street_changes:
  - corner: <corner id>
    date: 2023-06
    label: Jardin Drive redesign, phase 1
```

Dates and labels come from the city or a public source, cited in the config.
They are drawn on the timeline as marks and are what any rate test splits on.

### 4. Rate test (later, and only with care)

The obvious before/after count is misleading here, for two reasons:

- **Regression to the mean.** Corners picked because they had many crashes
  tend to have fewer afterwards anyway, and street changes go to bad corners.
  A raw before/after fall would credit the change with that.
- **City-wide changes.** Reporting drops, the TIMS/CCRS change and the COVID
  years move every corner's count.

The standard method in road-safety work is the Empirical Bayes before/after
study (Hauer, *Observational Before-After Studies in Road Safety*, 1997):

1. The expected "after" count without the change is the EB estimate from the
   "before" period (`prior_shape`, `predicted`, `observed` before), scaled
   by the length of the after period and by the city's other corners'
   change over the same years (the comparison group, which absorbs city-wide
   shifts).
2. The result is the ratio of the observed "after" count to that expectation,
   with an interval.
3. With few crashes the interval will span both "fewer" and "more"; the page
   then says that the records cannot tell, and gives no direction.

Run only where no reporting change falls inside the window. Expect Casita Way
to come out "cannot tell": two changes a year apart leave short periods.

## Open choices

- Crash-count threshold for showing a timeline, and how many ranked corners
  get one.
- Whether the timeline is in the map's corner panel only, or also on the city
  page's corner lists.
- Where street-change dates are kept (city config is proposed) and how they
  are cited.
- Whether the rate test is built at all (paused; see "Findings").

## Findings (exploration, 2026-12-09)

Throwaway analysis on the 22 site cities' crash maps and rankings (15,474 bike
crashes in the cities, 2015 to 2026). Nothing was committed but this summary;
the figures are totals, no crash rows.

### Crashes per corner

- Of 6,560 corners with a crash, 455 have 5 or more, 140 have 8 or more and
  41 have 12 or more (most of those 41 in San Francisco).
- 553 stand-out corners, of which 202 have 5 or more crashes.
- The top 10 ranked corners in each city (220): 81 have 5 or more, 12 have
  none, and only 21 are also stand-out, so including ranked corners roughly
  doubles the useful set. Outside San Francisco a typical top-10 corner has
  3 to 6 crashes in 11 years, about 0.3 to 0.5 a year.

### What a single-corner test can detect

Exact conditional test, one-sided 5%, 80% power. The table gives the largest
after/before rate ratio found that often (smaller means only bigger falls are
found).

| Crashes a year | 8 years before, 3 after | 6 before, 5 after |
| --- | --- | --- |
| 0.2 to 1 | not even a fall to zero | not even a fall to zero |
| 2 | 0.05 | 0.15 |
| 4 | 0.25 | 0.35 |

Pooled, at 0.4 crashes a year per site, 6 years before and 4 after: 10 sites
find a 70% fall, 20 a 55% fall, 40 a 40% fall, 80 a 30% fall. These are the
best case; correcting for regression to the mean and city-wide change widens
them.

### Jardin Drive at Casita Way

Four crashes at the corner (two in 2019–20, two in 2025) and seven on all of
Jardin Drive in eleven years. Los Altos as a whole recorded 7 bike crashes in
2023 and 4 in 2024, against 13 to 21 in other years, right across the
redesign years, and `city_drops` does not flag that dip because it recovered.
The answer there is "cannot tell"; a raw before/after count would point the
wrong way.

### Reporting and source

- COVID: every city fell about 35% in 2020–21 (1,445 in 2019, 1,022 in 2020,
  951 in 2021, across the 22).
- Palo Alto recorded 0 to 13 a year in 2022–25; `city_drops` flags it "around
  2023", though the fall began in 2022.
- Hayward and Alameda have no 2026 records; the latest year is short
  everywhere.
- CCRS-only records appear in every year (in Los Altos 5 to 26 a year before
  2026) and are most of 2026's: a blend, not a switch.

### San Francisco: a pooled test of protected lanes

- **Street changes.** DataSF's "MTA Bike Network Linear Features" (`ygmz-vaxd`,
  at data.sf.gov) lists each bikeway segment with its class, barrier
  (posts, parking, concrete, ...), and install and update year and month.
  About 675 protected (Class IV) segments; most were upgrades of painted
  lanes, so the date is in the update fields. Its `length` field reads zero,
  so measure from the geometry.
- **Method (rough).** One unit per street and change month, 2016–2025 (111
  units, 68 km). Crashes within 20 m before and after the change, leaving out
  3 months either side (9 when the month is unknown). Expected crashes after
  = crashes before × the change over the same months in crashes away from
  every protected lane (the comparison group, which absorbs COVID and
  reporting swings).
- **Result.** About 930 crashes before. Pooled after/expected **0.97** (95%
  roughly 0.87 to 1.08); 1.02 at 10 m and 0.96 at 35 m. No detectable change
  in counts, and pooled the test could find a fall of about 15%. Single
  streets range widely (Valencia 2025 0.39 on about 1.4 years after; Howard
  2019 0.38; 8th Street 2018 0.46; the Embarcadero 2022 0.63; Polk 2019 0.99;
  Market 2019 1.37), each with a wide interval.
- **Why 0.97 is not "protected lanes do not help":**
  1. Counts, not rates: protected lanes draw riders, so flat counts can be a
     falling rate per rider. DataSF's bike loop counters (`7j2t-hunp`, with
     install dates) could give volumes on some streets.
  2. No regression-to-the-mean correction; it would move the ratio up (less
     benefit), not down.
  3. Double counting: overlapping changes on one street, crashes where two
     treated streets meet, and a later change's "before" taking in an earlier
     lane.
  4. Crashes on cross streets within 20 m count, and the lane hardly touches
     them.
  5. Barrier types are pooled; concrete is about 130 segments and could be
     split out.

### Where this leaves the rate test

Single corners: not feasible. Pooled, in a city with many crashes and a dated
list of changes: feasible, and San Francisco has both. The work is in the
matching (items 3 and 4), exposure (item 1) and the Empirical Bayes correction
(item 2), and outside San Francisco in finding a list of changes at all.
Paused until that is worth taking on.

## Tests (when built)

Made-up crashes only: a corner with crashes across a TIMS/CCRS change; a
department drop at a corner it filed at and one it did not; an EB test on a
corner chosen for a high count whose rate did not change (the ratio's
interval should cover 1).
