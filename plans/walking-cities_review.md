# Review: walking maps for cities that cannot be ranked, and notes

- Loop: walking-cities-1. Reviewer: bsc-reviewer. Implementer: bsc-implementer (pane wF:p9). At most 3 rounds, 60 minutes from 2026-12-26T21:52:10Z.
- Base commit: c242762. Snapshot, round 1: /tmp/bsc-review/walking-cities-r1 (staged.diff, tree/).
- Tree: 8632b99f855e0dffecac3cc2fbf9c9e1ffe05848

## What it is meant to do

Geoff asked for private walking maps of more cities. This is the shared code only: no city's settings change, and Oakland stays the only city with walking on.

- `report map --walking` can be run without `--ranking`: the map then has the recorded crashes and Streets, and no Risky or Stand-out button. `--other-unranked` gives that city's crash map its switch, in place of `--other-ranking`.
- `walking_notes` in a city's settings: notes shown first in the walking map's caution box (`REPORTING`), before the reporting check's. On a phone, the short line is the first note's first sentence, not the general one about missing reports (`NOTES`).
- The Risky button and its help are left out only of a map with neither a ranked list nor any estimate (`RISKY`); `--top 0` keeps them.
- "1 street", not "1 streets", in the walking Streets view.
- `site.redraw` draws an unranked walking map again without a ranking.

Every crash map without the switch, and every one of a ranked city, keeps its data and its views.

## Checks

- `make check`: 2,910 passed, 1 skipped; lint and types pass.
- Drawn from real tables, locally, for nine of the cities asked for so far, Pleasanton without a ranking. Biking crashes, rankings, lists and data files equal the live folders' in each.
- Looked at in Chrome with this code, both maps of Pleasanton (unranked walking) and of one ranked city: at 390 px and 1280 px, print layout, and opened from a shared link to a corner (the right corner's pop-up opens). Pleasanton's walking map offers Crashes and Streets only, and its phone line and printed page say why. The switch and back keep the view and place. No page error.
- Known and not part of this change: a few corners' listed count differs from the crashes the page finds for them, because it matches by rounded position. That is on the live maps too, and gets its own pull request.

## Settled

- The floor of 100 crashes for a ranking stays.
- The notes are written by hand in the settings and are not checked against the records.

## Verdict, walking-cities-1, round 1

- Tree: 8632b99f855e0dffecac3cc2fbf9c9e1ffe05848
- WC-01 (confirmed, blocking) in src/bike_safety_ca/report/movement.py:1177 and 1233–1242. The English walking page prepends the city's notes to REPORTING before applying foot.reword to the entire array. I reproduced the result with the snapshot's WORDS rules. A valid walking_notes entry “Only bike crashes are ranked here. There are too few pedestrian crashes to rank.” becomes “Only pedestrian crashes are ranked here. There are too few pedestrian crashes to rank.” The phone shows just the incorrect first sentence. Reword the generated reporting warnings separately, then prepend the original notes and serialize the combined list. Add a page test that preserves a note mentioning bike crashes while still adapting a generated warning.
- Reviewed the CLI, switch, view controls and redraw paths. The reverse diff check passed. I did not rerun the full suite or browser checks.
- Verdict: changes required

## Handoff, round 2

- Snapshot: /tmp/bsc-review/walking-cities-r2 (staged.diff, tree/). Tree: b2b47952c728ad2bc82fc73de0a6247cddaa1225
- WC-01, fixed: the city's notes are joined after the reporting check's warnings alone are reworded (`movement.py`, `filled`). `test_the_citys_own_notes_keep_their_words` has the finding's own note beside a warning that is adapted.
- `make lint`, `make typecheck`; the 693 tests of the files that draw pages, redraw and read settings pass. The full `make check` runs again before the commit.

## Verdict, walking-cities-1, round 2

- Tree: b2b47952c728ad2bc82fc73de0a6247cddaa1225
- WC-01 resolved. Six isolated checks of the snapshot's reporting code passed with zero, one or two city notes, each with and without a generated warning. The original note retains “Only bike crashes are ranked here.” The generated warning correctly refers to pedestrian crashes. The new page regression test covers both together.
- No remaining blocking findings. The reverse diff check passed. I did not rerun the full suite or browser checks.
- Verdict: accepted
