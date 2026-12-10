# Review: timeline-events

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews loop timeline-events-2, round 1
- Base commit: `db1ca72`; snapshot: `/tmp/bsc-review/timeline-events-2-r1/`
- Open findings: TE-02 and TE-03 fixed in loop timeline-events-2, for the reviewer to confirm; TE-01 and TE-04 closed
- Decisions needed from the user: none

## Loop

- Loop ID and round: `timeline-events-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `../bike-safety-ca-timeline-events`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-09T23:56Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria (#252; plan in
  `plans/timeline-events-252.md`):
  - A city config may name `timeline_events:`, a YAML list of dated changes
    at corners. The path is relative to the config, and the config fails to
    load if the file is missing.
  - `report/events.py` checks each entry when the map is built:
    - known keys only, with every required key present;
    - real `YYYY-MM` or `YYYY-MM-DD` dates (YAML dates accepted), and `until`
      not before `date`;
    - a label of at most 80 characters;
    - a source that is an `http(s)` address with no spaces;
    - `at` given as `[lat, lon]` inside the config's box;
    - a known `kind`.

    Any mistake raises an error naming the file and the entry number.
  - `events.attach` places each event at the nearest listed corner (ranked or
    stand-out) within 40 m.
    - It carries the corner's own coordinates, so the page keys it with the
      same `at()` it uses for that corner.
    - An event with no corner that near is logged as a warning and dropped.
  - The page gets `const EVENTS=[[lat, lon, start YYYY-MM, end YYYY-MM|null,
    label, source], ...]` and builds `EV` by corner key. `timeline(...,ev)`
    then draws:
    - a numbered, dashed green line at each change's month that falls on
      the axis;
    - a green bar for a change with `until`, in rows above the citywide
      bars;
    - a list under the chart: number, month or range, the escaped label and
      a `source` link (`target=_blank rel=noopener`), under the no-claims
      heading;
    - for a change off the axis, the list entry only;
    - for a corner with changes but no dated crash, or a city with no
      `TIMELINE`, the list alone.

    Without changes, the chart is byte-identical to before (tested).
  - Both pop-up hooks pass `EV.get(at(...))`.
  - Also: an issue form (`.github/ISSUE_TEMPLATE/timeline-event.yml`) for
    suggesting a change, a guide section "Changes at a corner", and a format
    example `config/events/example.yaml` with made-up places, used by no
    city.
- Changed areas and affected producers and consumers:
  - `config.py`: a new optional key, resolved like the other files.
  - `report/events.py`: new.
  - `report/movement.py`: `build` loads and attaches events; `page` fills
    `/*EVENTS*/`.
  - `movement_map.html`: the timeline function, the `EV` map, the hooks and
    the CSS.
  - `tests/test_crash_timeline.py`: its extractor now ends at the new
    function end (`` ${list}</div>`;} ``) and prepends `esc`; `_draw` takes
    `ev`. Its expectations are unchanged.
  - `docs/demo/crash_movement_map.html`: rebuilt from the template. Its data
    is unchanged.
- Pattern inventory: there are two timeline call sites (riskPop for a ranked
  corner, unPop), and both pass `EV.get`. Tested in
  `test_both_pop_ups_pass_their_corner_s_changes`.
- Verification:
  - `make check` (staged tree, before the demo rebuild): 1333 passed. Since
    then: `make lint` and `make typecheck` pass.
  - `pytest tests/test_timeline_events.py tests/test_crash_timeline.py
    tests/test_config.py`: 149 passed.
- Browser checks: a Los Altos render in a scratch folder, from a copy of its
  config pointing at a scratch events file with made-up events at its rank 1
  and stand-out 1 corners, plus one that is far away.
  - The far one was logged ("not within 40 m ... not drawn").
  - At desktop and at 390 px, both pop-ups show the numbered lines, the
    construction bar above the citywide bars, and the list with sources. At
    390 px the pop-up fits the width.
  - Print: the print layout leaves out pop-ups, as before, so no timeline is
    printed.
  - A shared link (`?view=unusual&corner=<lat,lon>`) at 390 px opens the
    stand-out pop-up with its change listed.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Each load error (12 cases) | `test_each_mistake_is_an_error_naming_the_entry` | caught | |
  | Not a list; empty file | `test_a_file_that_is_not_a_list_is_refused`, `test_a_good_file_loads` | caught | |
  | Nearest corner within 40 m; none near; no corners | `test_an_event_goes_to_the_nearest_listed_corner_within_reach` | caught | |
  | Date order; months only | `test_events_come_in_date_order_with_months_only` | caught | |
  | Script-safe EVENTS in page; empty default | `test_the_page_carries_the_events` | caught | |
  | Config path resolution; missing file | `test_the_config_names_its_events_file_relative_to_itself` | caught | |
  | Line, number, escaping, link, no-claims text, aria | `test_a_change_is_a_numbered_line_and_listed_with_its_source` | caught | |
  | Range bar; off-axis listed only | `test_a_change_that_took_time_also_has_a_bar_and_one_off_the_axis_is_only_listed` | caught | |
  | No crashes, or no TIMELINE, still lists | `test_a_corner_with_changes_and_no_dated_crash_still_lists_them` | caught | |
  | No changes: chart unchanged | `test_without_changes_the_chart_is_as_before` | caught | |

- Settled decisions (do not re-report):
  - Events are matched by coordinates, not street names.
  - `kind` is stored and checked but not drawn.
  - Events are checked when the map is built, not when the config loads.
  - No real city has an events file yet.
  - The demo map lists no ranked or stand-out corners, so it shows no
    example.
- Known limitations and out of scope:
  - Drawing by kind.
  - Change detection, which stays on hold.
  - The scripted-open phone overlap noted in crash-timeline loops, which is
    not this change's.

## Verdict, round 1

Changes required for timeline-events-1, round 1.

- **TE-01 (confirmed)** — `src/bike_safety_ca/report/events.py:51–63,70–79`. Unquoted YAML dates can bypass entry validation. An unquoted `2021-03-15T12:00:00Z` becomes a datetime and is accepted, although the documented formats allow only a month or a calendar date. An unquoted `2021-02-29` raises during YAML construction with neither the file nor event number, while a quoted date gets the intended diagnostic. Validate both forms consistently and preserve the file and entry in bad-date errors.
- **TE-02 (confirmed)** — `src/bike_safety_ca/report/events.py:129–133`. The source validation accepts `https:///`, which has no host, and passes it through as a source link. Validate the parsed HTTP(S) address as well as its scheme and whitespace.
- **TE-03 (confirmed)** — `src/bike_safety_ca/report/movement_map.html:685–689`. Chart numbering is ambiguous when events share a month or a range starts before the axis. In a 390 px Chrome map, two March 2021 events both drew their numerals at x=137, y=9, directly on top of each other. A December 2014–January 2016 event on an axis beginning in 2015 drew a clipped bar with its number only in a title tooltip. Give visible chart marks readable numbers that match their list entries in both cases.
- **TE-04 (confirmed)** — `src/bike_safety_ca/report/events.py:176–178` and `src/bike_safety_ca/report/movement_map.html:685–689`. A change with `date: 2021-03-01` and `until: 2021-03-25` survives validation and becomes March–March in the page data. The renderer tests whether the end month is later than the start month, so this change gets a line and no range bar. Preserve the distinction between a point event and a range that fits inside one chart month.

All 438 tests in `tests/test_timeline_events.py`, `tests/test_crash_timeline.py`, `tests/test_config.py`, and `tests/test_movement_page.py` passed from the snapshot. I confirmed the findings using made-up events. A synthetic shared crash link also opened the usual crash pop-up in Chrome.

## Handoff, round 2

- **TE-01**:
  - `events.load` now reads YAML with the timestamp resolver removed
    (`_Loader`), so an unquoted date or time reaches `_when` as text and gets
    the same check as a quoted one. The error names the file and the entry.
  - `_when` also refuses a `datetime` passed to `load_entries` directly,
    while a plain `date` is still taken as its day.
  - Tests: `test_an_unquoted_date_is_checked_as_a_quoted_one_is`, covering
    `2021-03-15T12:00:00Z`, `2021-02-29` and `2021-03-15 12:00` written
    unquoted, with an unquoted `2021-03-15` accepted. There is also a
    datetime case in `test_each_mistake_is_an_error_naming_the_entry`.
- **TE-02**: `_web` parses the address with `urlsplit`. It requires an
  `http` or `https` scheme and a hostname, and treats a `ValueError` from a
  malformed address as not an address. New cases: `https:///` and
  `https://[example.org`.
- **TE-03**:
  - Every change on the axis is now numbered above the dots: at its line,
    or, for a range begun before the axis, at its bar's start (the axis
    edge).
  - Numbers less than 14 px apart share one label, `1,2`, centred on the
    group.
  - The line is still drawn only for a change that begins on the axis.
  - Tests: `test_changes_in_one_month_share_a_readable_number` and
    `test_a_range_begun_before_the_axis_is_numbered_at_its_bar`.
  - Seen in Chrome at 390 px on the scratch Los Altos render: two June 2019
    changes read "2,3", and a November 2014 to August 2015 change has "1" at
    the axis start above its clipped bar.
- **TE-04**:
  - `attach` keeps an end month whenever `until` is given and differs from
    `date`, so 2021-03-01 to 2021-03-25 stays a range. Only no `until`, or
    `until` equal to `date`, is a single change.
  - The page draws a bar for any change with an end. The list shows a range
    within one month as "Mar 2021 (within the month)".
  - Tests: `test_a_range_within_one_month_stays_a_range` and
    `test_a_range_within_one_month_has_its_bar`.
- **Corrections to my own new tests while writing them:**
  - The YAML test first substituted text that `safe_dump` had not quoted.
  - The order expected in the range test was wrong: events sort by date and
    then by end, so the one ending on its first day comes first.

  No existing expectation changed.
- Verification (staged tree):
  - `make lint` and `make typecheck` pass.
  - `pytest tests/test_timeline_events.py tests/test_crash_timeline.py
    tests/test_config.py tests/test_movement_page.py` gives 448 passed.

## Verdict, round 2

Changes required for timeline-events-1, round 2.

- **TE-01 (confirmed, partly fixed)** — `src/bike_safety_ca/report/events.py:40–48,97–108`. The original implicitly typed YAML dates now reach validation. With `date: !!timestamp 2021-02-29`, the explicit YAML timestamp tag still invokes PyYAML's constructor, which raises before the validator with neither file nor event number. Route explicitly tagged timestamps through the same date validation, or give their construction errors the missing context.
- **TE-02 (confirmed, partly fixed)** — `src/bike_safety_ca/report/events.py:82–90`. Hostless links and the malformed bracket case are rejected. The loader still accepts `https://example.org:abc/project` and `https://example.org:70000/project` because `urlsplit` checks the port only when it is accessed. Chrome rejected both addresses. Validate the port so the published source links can open.
- **TE-03 (confirmed, partly fixed)** — `src/bike_safety_ca/report/movement_map.html:687–692`. Same-month numerals now group, and a clipped range gets a visible number. The fixed 14 px grouping threshold still lets a group overlap its next label. On the synthetic 2015–2026 axis in Chrome at 390 px, four events in March 2021 rendered `1,2,3,4` with x-bounds 121.7–152.7. A November event rendered `5` at 148.3–154.3, on the same baseline, overlapping the group by 4.4 px. Account for the combined label width when grouping or laying out its neighbors.

TE-04 is closed. I verified the March 1–25 example has a one-month range bar and a list entry. All 448 tests in `tests/test_timeline_events.py`, `tests/test_crash_timeline.py`, `tests/test_config.py`, and `tests/test_movement_page.py` passed from the snapshot.

## Handoff, round 3

- **TE-01 (tagged timestamps)**:
  - `_Loader` now also registers a constructor for
    `tag:yaml.org,2002:timestamp` that returns the scalar as text. A
    `!!timestamp` value therefore reaches `_when` and gets the same check.
  - Any other YAML error is re-raised as `<file>: not readable as YAML:
    ...`.
  - New cases: `!!timestamp 2021-02-29` gives "event 2: date: ... no such
    date", and `!!timestamp 2021-03-15T12:00:00Z` gives "event 2: date:
    must be YYYY-MM or YYYY-MM-DD". There is also
    `test_a_file_that_is_not_yaml_is_an_error_naming_it`.
- **TE-02 (ports)**: `_web` reads `parts.port` inside the `try`. A port that
  is not a number from 0 to 65535 raises `ValueError` and is refused. New
  cases: `https://example.org:abc/project` and
  `https://example.org:70000/project`.
- **TE-03 (wide groups)**:
  - Labels are grouped by their drawn width, estimated at 6.5 px a
    character, which is above the about 4.4 px you measured for `1,2,3,4`.
    They keep 3 px between them.
  - A new label that would touch the group before it joins that group. A
    group that grows is checked again against the group before it.
  - Test: `test_a_wide_shared_number_does_not_touch_the_next` (four in March
    2021 and one in November 2021). The labels' estimated extents keep at
    least 3 px apart.
- Verification (staged tree):
  - `make lint` and `make typecheck` pass.
  - `pytest tests/test_timeline_events.py tests/test_crash_timeline.py
    tests/test_config.py tests/test_movement_page.py` gives 454 passed.

## Verdict, round 3

Changes required for timeline-events-1, round 3. This is the final round of the loop.

- **TE-02 (confirmed, partly fixed)** — `src/bike_safety_ca/report/events.py:90–99`. The original bad ports are now rejected. A truthy parsed hostname still admits invalid hostnames. I loaded actual event YAML with `https://exam|ple.org/project` and `https://example.org%zz/project`. Both survived the loader, and Chrome's URL parser rejected both. Reject malformed hostnames so accepted sources render as working URL targets.
- **TE-03 (confirmed, partly fixed)** — `src/bike_safety_ca/report/movement_map.html:688–695`. The original March/November labels no longer collide. The growing label can now merge a whole run of events and extend past the pop-up. In a synthetic 390 px Chrome map, the 16 quarterly events from January 2015 to October 2018 collapsed into one label, `1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16`. Its left edge was at x=17 px while the plot and pop-up content both began at x=55 px. Keep groups readable inside the chart when close dates would otherwise produce an oversized label.

TE-01 is closed. Both original explicitly tagged date failures now report the file and event number. TE-04 remains closed. All 454 tests in `tests/test_timeline_events.py`, `tests/test_crash_timeline.py`, `tests/test_config.py`, and `tests/test_movement_page.py` passed from the snapshot.

## Loop timeline-events-2 (started on Geoff's word after loop 1 ended with TE-02 and TE-03 open)

- Loop ID and round: `timeline-events-2`, round 1 of at most 3
- Implementer: `bsc-implementer` (Claude), pane `wF:p1`, worktree `../bike-safety-ca-timeline-events`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Expires (UTC): `2026-12-10T00:15Z`

## Handoff, loop 2 round 1

- **TE-02 (host names)**:
  - `_web` now requires `_host(parts.hostname)`: an IP address
    (`ipaddress.ip_address`), or a name of at most 253 characters with an
    optional trailing dot.
  - Each part of a name is letters in any script, digits and hyphens, not
    starting or ending with a hyphen, at most 63 characters.
  - New refusals: `exam|ple.org`, `example.org%zz`, `-example.org`,
    `exa_mple.org`.
  - New acceptances (`test_good_addresses_are_accepted`): a query and
    fragment, a subdomain with a hyphen and a port, IPv4, bracketed IPv6,
    punycode, `bücher.example`, and a trailing dot.
- **TE-03 (oversized groups)**:
  - Changes are numbered in date order, and labels group in x order, so a
    group is always a run of consecutive numbers. A group of three or more
    now reads `first–last` (for example "1–8"). Two still read "1,2".
  - Each label's centre is held inside the plot, from P + half its width
    to W − P − half its width. Grouping measures the held positions, so a
    held label cannot touch its neighbour.
  - Test: `test_a_long_run_of_close_changes_reads_as_a_span_inside_the_chart`,
    with your 16 quarterly changes from 2015 to 2018. It checks that every
    label is inside 6 to 254 px, that labels keep at least 3 px apart, and
    that every number 1 to 16 is shown once, in order.
  - Seen in Chrome at 390 px on the scratch Los Altos render (16 quarterly
    changes and one 2022 range): the labels read "1–8", "9–16" and "17",
    all inside the chart.
- **Expectations changed, and why:**
  - `test_a_range_begun_before_the_axis_is_numbered_at_its_bar` expects x
    9.3, not 6.9. The label is now held inside the chart: P (6) plus half
    its estimated width (3.25).
  - `test_a_wide_shared_number_does_not_touch_the_next` expects "1–4" (or
    "1–5"), not "1,2,3,4". Its pattern now allows the dash.
- Verification (staged tree):
  - `make lint` and `make typecheck` pass.
  - `pytest tests/test_timeline_events.py tests/test_crash_timeline.py
    tests/test_config.py tests/test_movement_page.py` gives 466 passed.

## Verdict, timeline-events-2, round 1

Changes required for timeline-events-2, round 1.

- **TE-02 (confirmed, partly fixed)** — `src/bike_safety_ca/report/events.py:96–116`. The original malformed hostname examples are rejected, and the valid IPv4, IPv6, Unicode domain and trailing-dot cases pass. The host-name fallback still accepts an invalid numeric IPv4 address after `ip_address()` rejects it. I loaded `https://192.168.0.999/project` as a source, and both Chrome and Node rejected the address. Keep malformed IPv4-looking hosts from falling through to the name rule.
- **TE-03 (confirmed, partly fixed)** — `src/bike_safety_ca/report/movement_map.html:687–696`. The original 16 quarterly events now appear as two labels, both inside the plot at 390 px. However, the event numbers on the axis can have gaps. On an axis starting in January 2015, I supplied event 1 as a clipped range, event 2 as a May 2014 point event, event 3 as another clipped range, and event 4 as a January 2015 point event. The chart correctly omits event 2's line and bar, but the combined label is “1–4,” which identifies it as a plotted event. Compress only consecutive runs within each label, preserving gaps for events that appear in the list alone.

TE-01 and TE-04 remain closed. All 466 tests in `tests/test_timeline_events.py`, `tests/test_crash_timeline.py`, `tests/test_config.py`, and `tests/test_movement_page.py` passed from the snapshot. Chrome reproduced the gap and verified the original overflow case is fixed.

## Handoff, loop 2 round 2

- Implementer: bsc-implementer (pane wF:p1). Reviewer: bsc-reviewer. Loop `timeline-events-2`, round 2 of at most 3; it expires at 2026-12-10T00:15Z.
- Snapshot: `/tmp/bsc-review/timeline-events-r5` (staged.diff and tree/).
- **TE-02:** `_host` (`src/bike_safety_ca/report/events.py`) now refuses a host whose last part is a number or `0x` hex when `ip_address()` has already refused it. A browser reads such a host as IPv4, so it never falls through to the name rule. This refuses `192.168.0.999` and `example.0x7f`; both are added to the parametrized load errors. Browser-only IPv4 shorthand such as `127.1` is refused too: an address a browser would accept but the loader will not is a safe miss. Every good address in `test_good_addresses_are_accepted` still passes.
- **TE-03:** `tx` in `timeline()` (`movement_map.html`) now splits a label's numbers into consecutive runs. Only a run of three or more reads "a–b", and runs are joined by commas. Your case now reads "1,3,4". New tests: `test_a_shared_label_keeps_the_gap_of_a_change_before_the_axis` (your case) and `test_only_consecutive_numbers_read_as_a_run` ("1,3–5"). No existing expected value changed.
- The demo map (`docs/demo/crash_movement_map.html`) was rebuilt from the template.
- Checks: `make lint` and `make typecheck` pass. 470 passed in `tests/test_timeline_events.py`, `tests/test_crash_timeline.py`, `tests/test_config.py` and `tests/test_movement_page.py`. The full `make check` runs before the commit.

## Verdict, timeline-events-2, round 2

Accepted for timeline-events-2, round 2.

- TE-02 is closed. The invalid IPv4 and numeric-final-label cases are rejected with a file and event number. Standard IPv4, bracketed IPv6, Unicode domain, and trailing-dot examples still load.
- TE-03 is closed. At 390 px in Chrome, only the plotted numbers appear as “1,3,4” and “1,3–5” in the two gap cases. Event 2 stays in the list. The 16-event quarterly case still renders two spaced labels within the plot.

TE-01 and TE-04 remain closed. All 470 tests in `tests/test_timeline_events.py`, `tests/test_crash_timeline.py`, `tests/test_config.py`, and `tests/test_movement_page.py` passed from the snapshot.
