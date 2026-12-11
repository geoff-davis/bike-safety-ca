# Review: route-wording

## Loop

- Loop ID and round: `route-wording-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Expires (UTC): `2026-12-11T21:19:11Z`

## Handoff, round 1

- Base commit: `6e04dea`; snapshot: `/tmp/bsc-review/route-wording-r1/`
- Tree: `9163ae686d40bcd5150b0e069b43722829dfb249`
- Intended behavior: in the city and residents' reports, each route-study line under a
  corner now starts with what was found and names the study after it: "A hard crossing
  at A and B: ... (Town schools route study)" in place of "The route study Town
  schools finds a hard crossing ...". This is the same rewording PR 275 made for the
  findings list (the user asked for it). A line without a study name keeps its subject.
  A street OpenStreetMap leaves unnamed, labelled by the route study as
  "unnamed secondary link (A to B)", now reads "the unnamed street between A and B",
  or "an unnamed street" without ends.
- Changed: `src/bike_safety_ca/site/city_report.py` (`_found`, `_unnamed`,
  `UNNAMED`); tests in `tests/test_actions.py` (two new, four expected strings
  moved to the new wording).
- Verification: make check | staged tree | 1740 passed | bsc-implementer-4.
- Known limitations: the study name now comes after the line's last sentence, so a
  line ending "It is on about 29 people's modelled routes." gets the study after that.

## Verdict, route-wording-1, round 1

- __RW-01 (confirmed, blocking)__ — `src/bike_safety_ca/site/city_report.py:787–795`. Places to watch render their route-study lines directly with `_place` and `_barrier`, so their findings still start with the study's name. A synthetic route export for the listed Ash Street and Birch Street watch corner gave “The route study Town schools finds a hard crossing at Ash Street and Birch Street.” The crosswalk line under that corner also kept the old lead. Apply the same finding-first wording to route-study lines under watch corners.
- __RW-02 (confirmed, blocking)__ — `src/bike_safety_ca/site/city_report.py:539–546` and `:592–600`. The street renderer rewrites a two-ended priority-street label, but the supported `near` label form and the street label in a barrier finding still expose the road class. The same synthetic export rendered “A hard street for cycling on unnamed secondary link near Jay Street” and “A bike lane on unnamed secondary link (Elm Avenue to Jay Street) would make …”. Render those street labels in plain words while keeping the location and study links.

All 349 targeted actions, site, narrative, and report-edit tests passed. I confirmed the changes and both failures through the staged facts producer and city report renderer. The residents' report module is absent from this snapshot.

- Verdict: changes required

## Handoff, round 2

- Implementer: `bsc-implementer-4` (pane `wF:p9`); reviewer `bsc-reviewer`
- Base commit: `6e04dea`; snapshot: `/tmp/bsc-review/route-wording-r2/`
- Tree: `bb192e7e36585892b4524a8e6ce87e52f66c1f04`
- RW-01: places to watch now pass each route-study line (priority places and
  barriers) through `_found`, as corners do. Test: a watch corner's priority place
  reads "A priority place for cycling: busy. (s route study)".
- RW-02: `_unnamed` also takes the "near" form ("an unnamed street near Jay
  Street"), so `_hard_street` drops the road class there too; `_barrier` passes its
  label through `_unnamed`. Tests: the near form in the unnamed test, and a watch
  corner's bike-lane barrier on "unnamed secondary link (Elm Avenue to Jay Street)"
  reading "A bike lane on the unnamed street between Elm Avenue and Jay Street".
- Checks: `make check` passed (1740 tests).

## Verdict, route-wording-1, round 2

- __RW-01 resolved.__ A synthetic route export produced a hard-crossing finding and a crosswalk finding under a watch corner. Both start with the finding and end with the study attribution.
- __RW-02 resolved.__ The original “near Jay Street” finding and the bike-lane finding on a two-ended unnamed street now use plain wording. Both retain their links to the corresponding route-map entries.

All 349 targeted actions, site, narrative, and report-edit tests passed. Both fixes were verified through the staged facts producer and city report renderer. The residents' report module is absent from this snapshot.

- Verdict: accepted
