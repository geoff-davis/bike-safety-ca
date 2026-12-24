# Local knowledge on the crash timeline (#252)

Follows #242 and #251. The timeline in a ranked or stand-out corner's pop-up
shows its crashes by month against citywide reporting context. This adds dated
changes at the corner, known locally: a protected lane opened, a signal
retimed, a crossing rebuilt, construction.

## Decisions

- **Where events live.** A city config may name an events file:
  `timeline_events: events/<city>.yaml`. Like the other files a config names,
  its path is relative to the config. Events are added and changed through
  pull requests, so each one is reviewed and has a history. A file that is not
  named in a config is not read.
  (Since 2026-12-24 a city's street change lists, named in
  `config/streets/change_files.yaml`, are read as well, with no setting in its
  config. Only Los Altos's config had named one, so the maps of the cities whose
  lists came later marked no change on any timeline.)
- **One event:**

  ```yaml
  - corner: Main St and 1st Ave   # for people reading the file; not matched on
    at: [37.3790, -122.1150]      # latitude, longitude of the intersection
    date: 2021-03                 # YYYY-MM or YYYY-MM-DD
    until: 2021-09                # optional: the end of a change that took time
    label: Protected bike lane opened on Main St
    kind: protected_bike_lane
    source: https://example.org/council-minutes-2021-03
  ```

  `kind` is one of `bike_lane`, `protected_bike_lane`, `signal`, `crossing`,
  `traffic_calming`, `road_diet`, `construction`, `other`. It is not drawn
  yet. It is there so that a later pooled before-and-after analysis (#242's
  findings) can group changes.
- **Checks on load.** An unknown key, a missing key, a date that doesn't
  exist, `until` before `date`, a label over 80 characters, a source that is
  not an `http(s)` address, an `at` outside the config's latitude and
  longitude box, or an unknown kind is an error naming the file and entry.
  YAML reads an unquoted `2021-03-15` as a date, and that is accepted.
- **Matching to a corner.** Each event goes to the nearest corner the page
  lists (ranked or stand-out) within 40 m of its `at`. An event with no listed
  corner within 40 m is logged as a warning and left out: the corner may simply
  not be listed in this ranking.
- **Drawing.**
  - A green dashed line runs up through the dots at the event's month. A range
    also gets a green bar spanning it, in its own row above the reporting bars.
  - Each event is numbered on the chart.
  - Below the chart, a list gives each event: number, month, label, and its
    source as a link.
  - An event outside the axis is listed but not drawn.
  - A listed corner with events but no dated crashes still shows the list.
- **No claims.** The list is headed "Changes here, from local knowledge". It
  says the map does not judge what any change did, keeping #242's stance.
- **Suggesting an event without code.** An issue form,
  `.github/ISSUE_TEMPLATE/timeline-event.yml`, asks for the same fields. A
  maintainer checks the source and adds the event.
- **No made-up events for real cities.** `config/events/example.yaml` shows
  the format with made-up places and links, and no city uses it. The demo map
  lists no ranked or stand-out corners, so an example there would not show.
  No real city has a file yet; each will be filled from local knowledge,
  with sources.

## Not now

- Drawing by kind (icons or colours per kind).
- Matching by street names instead of coordinates.
- Feeding events into change detection, which stays on hold.
