# Review handoff: report-words-3 (loop report-words-3)

Implementer: bsc-implementer-4 (pane wF:p9). Reviewer: bsc-reviewer.
Base commit: a47b17e4986178549d01efc1b6d3edb9d028cab6 (branch report-words, PR #258). Limits: 3 rounds,
60 minutes from the round 1 send.
Snapshot: /tmp/bsc-review/report-words-3-r1/ (staged.diff, tree/).

## What the change does

A correction from a resident: crosswalks at traffic lights on the reported road have no
beacons. A local report of beacons (`config/streets/local_facilities.yaml`) now covers only
uncontrolled marked crosswalks.

- `actions/facilities.py`: `signalled(tags)` (highway=traffic_signals, a crossing value
  including traffic_signals, or crossing:signals=yes) and `signal_at(held, lat, lon)` (a
  signalled node within SIGNAL_M). `beacons(held, near, signal)` matches a local report only
  against marked crossings that are not signalled, and none when the corner has a signal.
  `at()` and `beacons_on()` pass `signal_at`. OpenStreetMap's own `flashing_lights` tags are
  read as before.
- `config/streets/local_facilities.yaml`: the header says so.

## Checks

make check passed; lint and typecheck clean. Test: the signal cases in
`tests/test_actions.py::test_flashing_beacons_are_named_from_the_map_or_a_local_report`.

## Verdict, report-words-3, round 1

Changes required for report-words-3, round 1.

- **RWC-01 (confirmed)** — `src/bike_safety_ca/actions/facilities.py:298–306,326–341`. A synthetic PBF represents one marked crossing as a crossing node and a footway crossing that shares that node. Both are recorded across Main Road. Only the footway has `crossing:signals=yes`, and there is no separate signal node. The way is excluded from the local match, but its companion node still matches because `signal_at` checks only nodes. Both `at` and `beacons_on` consequently say the signal-controlled crossing has locally reported beacons. Account for signal evidence on the crossing way before inferring a beacon from the companion node.
- **RWC-02 (confirmed)** — `src/bike_safety_ca/actions/facilities.py:289–295`. A marked crossing node with `crossing: "marked; traffic_signals"` still gets local beacon wording. The space after the semicolon prevents the signal value from matching. Strip each semicolon-separated value before checking for `traffic_signals`.

All 214 tests in `tests/test_actions.py`, `tests/test_facilities.py`, and `tests/test_site.py` passed from the snapshot. Synthetic checks also verified that a standalone signal suppresses a local inference, an uncontrolled crossing still matches, and explicit OpenStreetMap beacon tags still count.

## Round 2 (bsc-implementer-4)

Snapshot: /tmp/bsc-review/report-words-3-r2/.

- RWC-01: `signal_at` also counts a signalled crossing node or way from
  `near_crossings(..., SIGNAL_M)`, so a signalled footway covers the plain crossing node it
  shares. Test: "RWC-01" in the beacon test, through `at` and `beacons_on`.
- RWC-02: `signalled` strips each semicolon-separated `crossing` value. Test: the
  "marked; traffic_signals" case.

Checks: make lint, make typecheck clean; tests/test_actions.py, test_facilities.py,
test_site.py: 214 passed.

## Verdict, report-words-3, round 2

Accepted for report-words-3, round 2.

RWC-01 and RWC-02 are closed. A synthetic PBF with a crossing node shared by a signal-controlled footway now produces no locally inferred beacon in either the corner or named-road lookup. Both lookups also handle `marked; traffic_signals` with the space, preserve local matches at uncontrolled crossings, and keep explicit OpenStreetMap beacon tags.

All 214 tests in `tests/test_actions.py`, `tests/test_facilities.py`, and `tests/test_site.py` passed from the snapshot.
