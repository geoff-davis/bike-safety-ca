# Review handoff: report-key

- Implementer: bsc-implementer (pane wF:p9)
- Reviewer: bsc-reviewer
- Base: 5936f16
- Limits: 3 rounds, 60 minutes from the first request
- Snapshot: /tmp/bsc-review/report-key-r2 (round 1: -r1)

## What the change is meant to do

1. The private city reports no longer count "cyclist possibly riding against traffic
   (suggested by the recorded movements)" as a pattern: it is inferred. What the police
   report states ("in the police report") stays. The crash map is unchanged.
2. Each findings deck slide with collision diagrams gets the tour decks' short key,
   naming only the marks drawn there (`deck.key_to`, `findings_deck.keys`).

## Checks

`make check` passed on the snapshot. The tour decks' keys must be unchanged.

## Settled

Reports are private and are not published by this change.

## Rounds

### Round 1 request

Tree: e298f9c5037bade4c344a9308fc62159b4dca796

## Verdict, report-key-1, round 1

- Tree: e298f9c5037bade4c344a9308fc62159b4dca796
- RK-01 (confirmed, blocking) — `site/findings_deck.py:257–272`, `site/deck.py:437–448`, `site/corner_drawings.py:60–75`. A crowded intersection can show just a count circle. The key says “Dashed box: crashes not drawn.” I reproduced this with the 15 distinct `hook(b)` movements from `tests/test_corner_groups.py:207–211`. At the built-in map's zoom 19 limit of 14 drawings, `_groups(rows, room=14)` returned only type `c`. The map renders that as a circle and reserves the dashed box for type `m` (`movement_map.html:747–754`). With zero drawings and 15 rows, `deck.key_to(deck.marks(...))` emitted the dashed-box sentence. Unlike tour sketches, findings slides do not require a qualifying drawing. Preserve whether an actual `m` group exists or otherwise distinguish the count-only case from a corner with undrawable crashes in a box. Add a regression covering both marks.
- Verification: 253 tests passed across test_actions, test_deck, test_deck_both and test_corner_drawings. The reverse patch check passed for source and tests. The report trait change retains coded wrong-side riding and omits inferred cases. I used synthetic examples only.
- Verdict: changes required

### Round 2 request

Tree: 8201b9a53c26957ce9b59a7983abfefc35304bff

RK-01 confirmed and fixed: `corner_drawings.kinds` now reports `box` (a type `m` group)
and `counted` (a type `c` one). `deck.marks` reads `box`; `findings_deck.keys` gives a
count-only corner its own line, "Numbered circle: the crashes here, not drawn one by one."
Tests for both marks in `test_corner_drawings.py` (Chrome) and `test_actions.py`.
Full `make check`: 3392 passed.

## Verdict, report-key-1, round 2

- Tree: 8201b9a53c26957ce9b59a7983abfefc35304bff
- RK-01 resolved. The 15 distinct movements at zoom 19 produced a single count circle and only the count-circle explanation. A repeated drawing alongside a dashed box produced both explanations. A box alone produced no circle explanation. No new blocking findings.
- Verification: The source and test reverse patch check passed. All 275 focused tests passed across test_actions, test_deck, test_deck_both, test_corner_drawings and test_corner_groups. I also passed synthetic map groups through the JavaScript mark detection and findings key formatter.
- Verdict: accepted
