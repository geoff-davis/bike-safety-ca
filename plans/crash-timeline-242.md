# Per-intersection crash timeline (#242): design note

Not to be built now. This note records what the issue asks for, what the code
already has, and the choices to settle before building it.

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
- **Source.** Every record carries `source` (`tims` or `ccrs`), so where the
  source changes can be read from the records, not typed in.
- **Background model.** `fit_street_model`'s per-site table has `observed`,
  `predicted` and `prior_shape`, the pieces an Empirical Bayes before/after
  test needs.
- **The crash map** already has each crash's date and its stand-out list.

## Proposed shape

### 1. The timeline itself (no claims)

A strip of dots on a time axis, one per crash, coloured by severity as the
map colours them. It claims nothing, so it is honest at any count.

- Shown for stand-out corners first. A threshold of its own (say 5 crashes)
  is a later choice; two dots make a thin picture but not a wrong one.
- The axis spans the city's whole record period, not the corner's first to
  last crash, so empty years read as empty.
- Shaded at the end where the records stop and where the last year is
  unfinished (reports come in late: `last_year_ends`).
- Lives in the crash map's corner panel, opened from a stand-out corner.
  It needs no new data on the page beyond what the map has.

### 2. Marks for reporting changes

- **Department drops and stops.** Marked at a corner only when the department
  named in `city_drops` filed at least one crash at that corner; otherwise the
  city-wide note stands alone. The mark uses `from_year` for a step and the
  start of the judged year for a recent stop, worded as "by", since the
  change came by then, perhaps earlier (as `drop_notes` says).
- **Source change.** The date the city's records go from TIMS to CCRS, from
  `source`. Marked once on the axis, not per crash.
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

- Threshold for showing a timeline (stand-out alone, or a crash count too).
- Whether the timeline is in the map's corner panel only, or also on the city
  page's stand-out list.
- Where street-change dates are kept (city config is proposed) and how they
  are cited.
- Whether the rate test is built at all, or the timeline with marks is enough.

## Tests (when built)

Made-up crashes only: a corner with crashes across a TIMS/CCRS change; a
department drop at a corner it filed at and one it did not; an EB test on a
corner chosen for a high count whose rate did not change (the ratio's
interval should cover 1).
