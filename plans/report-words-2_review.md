# Review handoff: report-words-2 (loop report-words-2)

Implementer: bsc-implementer-4 (pane wF:p9). Reviewer: bsc-reviewer.
Base commit: bec86f67625e221500e0373a048c0f10ad0e51da (branch report-words, PR #258). Limits: 3 rounds, 60 minutes from the round 1 send.
Snapshot: /tmp/bsc-review/report-words-2-r1/ (staged.diff, tree/).

## What the change does

City action reports name marked crosswalks with push-button flashing beacons.

- `actions/facilities.py`: `beacons()` returns "osm" when a marked crossing within NEAR_M carries
  `flashing_lights` other than "no", "local" when a local-knowledge entry's road matches the crossing's
  street names, else ""; `at()` returns it as `beacon_crossings`.
- `actions/facts.py`: `local_facilities(path, city)` reads `config/streets/local_facilities.yaml`,
  requiring road, `facility: beacons` and a source; `facts(..., local=())` passes them through.
- `site/build.py` passes the file next to the street changes file.
- `site/city_report.py` `_mapped`: "marked crosswalks with push-button flashing beacons", plus
  " (local report; not yet in OpenStreetMap)" for a local source.
- New `config/streets/local_facilities.yaml`: San Antonio Road in Los Altos, source a resident's local knowledge, Dec 2026.

## Settled

OpenStreetMap is not edited. No route scoring change here (filed upstream as walkbike-routes #184).

## Checks

make check: 1478 passed; lint and typecheck clean. New test: tests/test_actions.py
`test_flashing_beacons_are_named_from_the_map_or_a_local_report`; tests/test_facilities.py updated.

## Verdict, report-words-2, round 1

Changes required for report-words-2, round 1.

- **RWB-01 (confirmed)** — `src/bike_safety_ca/actions/facilities.py:284–306`. A nearby marked `footway=crossing` way tagged `flashing_lights=button` produces `marked_crossings: true` and an empty `beacon_crossings`. A node carrying `crossing=marked` without `highway=crossing` behaves the same way. Both already count as crossings. Use that same set of nearby nodes and ways for beacon detection.
- **RWB-02 (confirmed regression)** — `src/bike_safety_ca/actions/facts.py:663–674`. Put a plain marked crossing across Main Road and a button-activated crossing across Side Street within the same corner's radius. A priority route crossing of Main Road then reads “even with marked crosswalks with push-button flashing beacons there.” Filtering sets `marked_crossings` for the named road but leaves the corner-wide `beacon_crossings` intact. Keep the named-road description scoped to the same crossing evidence.
- **RWB-03 (confirmed)** — `src/bike_safety_ca/actions/facts.py:1558–1562` and `src/bike_safety_ca/site/build.py:3110–3115`. For a synthetic city with a matching local entry in the file beside `changes.yaml`, the site facts include a local beacon but the documented facts export omits it. The report therefore cannot be checked against its exported facts. Load the same local input through both entry points.
- **RWB-04 (confirmed)** — `config/streets/local_facilities.yaml:1–3` and `src/bike_safety_ca/actions/facilities.py:271–273`. The config says the report names the local source. The source is required but discarded, so a synthetic source “Synthetic reference A” appears in neither the site facts nor the report. Preserve the matching source in the facts and attribute the local claim in the report.
- **RWB-05 (confirmed)** — `src/bike_safety_ca/actions/facts.py:1178–1183`. A local entry with `road: ' '` passes validation and assigns a beacon to an unrelated named crossing because the blank road matches any name with a space. Require a nonblank string for the road and source before matching or rendering.
- **RWB-06 (confirmed)** — `src/bike_safety_ca/actions/facilities.py:268–270` and `src/bike_safety_ca/site/city_report.py:467–475`. A marked crossing tagged `flashing_lights=automatic` is described as push-button activated. The test for any non-`no` value can establish lights are present, but the wording needs separate evidence of button activation.

All 213 tests in `tests/test_actions.py`, `tests/test_facilities.py`, and `tests/test_site.py` passed from the snapshot. Synthetic cuts, facts, and report renderings reproduced the findings.

## Round 2 (bsc-implementer-4)

Snapshot: /tmp/bsc-review/report-words-2-r2/. Each finding is answered and tested in
`tests/test_actions.py::test_flashing_beacons_are_named_from_the_map_or_a_local_report`
(RWB-01, -02, -04, -05, -06), `test_write` (RWB-03), and the hard-crossing sentence in the test
around "Beacons from a local report carry their own source".

- RWB-01: `facilities.near_crossings()` collects every crossing node (highway=crossing or a
  `crossing` tag) and crossing way within reach, with its `on` names; `beacons()` reads those.
- RWB-02: `facilities.beacons_on()` checks only crossings across the crossed roads within
  SIGNAL_M; `_crosswalk_check` replaces the corner-wide beacon fields with it when it narrows.
- RWB-03: `facts.write()` reads `LOCAL` beside `--changes`, as `site/build.py` does.
- RWB-04: `beacon_source` is kept in the facts; the report says "(local report: <source>; not yet
  in OpenStreetMap)", or in the hard-crossing sentence "that a local report (<source>) says have …".
- RWB-05: road and source must be non-blank strings; matching uses the stripped road.
- RWB-06: `beacon_button` is true only for `flashing_lights=button` (and for local reports, which
  are of push-button beacons); otherwise the words are "flashing beacons".
Also changed since round 1: the hard-crossing sentence gives a local report's beacons their own
source after OpenStreetMap's, instead of inside the OpenStreetMap-dated phrase.
Checks: make lint, make typecheck clean; tests/test_actions.py, test_facilities.py, test_site.py: 213 passed.

## Verdict, report-words-2, round 2

Changes required for report-words-2, round 2.

- **RWB-03 (confirmed, partly fixed)** — `src/bike_safety_ca/site/build.py:280,3110–3115` and `src/bike_safety_ca/actions/facts.py:1567–1571`. With `config/streets/local_facilities.yaml` present and the optional `changes.yaml` absent, the facts exporter still reads the local file beside the configured changes path. The site loader sets `site.changes` to `None`, so its report skips the same local file. I reproduced the divergence through both entry points. Adding an empty redesign file makes both report the beacon. Resolve the local file independently of whether the optional redesign file exists.
- **RWB-04 (confirmed, partly fixed)** — `src/bike_safety_ca/site/city_report.py:374–389`. A retained walking crossing whose only unscored reason is “no marked crosswalk on the map” takes the check-on-site branch. Its named-road facts contain a marked crossing, a local beacon and the named source, but that branch prints only “maps marked crosswalks there: check on site,” omitting both the beacon and its source. Keep the source attribution in this branch too.

RWB-01, RWB-02, RWB-05 and RWB-06 are closed. Synthetic cases confirmed beacon detection for crossing ways and crossing-tagged nodes, no side-street beacon attribution to the named road, rejection of invalid road and source text, and generic flashing-beacon wording for automatic lights.

All 213 tests in `tests/test_actions.py`, `tests/test_facilities.py`, and `tests/test_site.py` passed from the snapshot.

## Round 3 (bsc-implementer-4)

Snapshot: /tmp/bsc-review/report-words-2-r3/.

- RWB-03: `Site.local` is set by `build.load` from `config/streets/local_facilities.yaml` beside
  site/ whenever that file exists, independent of `changes.yaml`; the report build reads
  `site.local`. Test: `tests/test_site.py::test_local_reports_are_read_without_a_street_changes_file`.
- RWB-04: the check-on-site sentence carries the local beacons and source too ("maps marked
  crosswalks there that a local report (<source>) says have … (not yet in OpenStreetMap): check
  on site"). Test: in `tests/test_actions.py`, after "With no other reason".
Checks: make lint, make typecheck clean; tests/test_actions.py, test_facilities.py, test_site.py: 214 passed.

## Verdict, report-words-2, round 3

Accepted for report-words-2, round 3.

RWB-03 and RWB-04 are closed. A synthetic site without a redesign file now shows the same local beacon and source in the site report and the exported facts. The retained crossing with no other reason also attributes the local beacon in its check-on-site sentence. RWB-01, RWB-02, RWB-05 and RWB-06 remain closed.

All 214 tests in `tests/test_actions.py`, `tests/test_facilities.py`, and `tests/test_site.py` passed from the snapshot.
