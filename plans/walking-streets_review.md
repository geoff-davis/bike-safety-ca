# Review: walking-streets

## Loop

- Loop ID and round: `walking-streets-1`, round 1 of at most 3
- Implementer: `bsc-implementer` (Claude), pane `wF:p9`; reviewer: `bsc-reviewer` (Codex)
- Base commit: `82135360562216b1bb71b315c72615c5a91df532` (main)
- Expires (UTC): `2026-12-26T19:53:40Z`

## Handoff, round 1

- Tree: `5b922280df0c6267c5f40397865c31c65aecd596` (without this file); snapshot: `/tmp/bsc-review/walking-streets-r1/`
- Purpose: a simple Streets view on the walking map: the 10 city streets with the most recorded
  pedestrian crashes, drawn and shaded as the crash map's Streets to study. Counts only, no
  estimate; never called "streets to study". Biking maps must stay byte for byte as they were.
- How: `corridors.load(walking=)` reads pedestrian crashes; `study_streets.recorded` ranks by
  `matched` crashes; `lines` gives `pm` (per mile) where there is no estimate; the template's
  `/*?walking*/` parts and `walking.WORDS` change the words, the table and the colour.
- Checks: `make lint`, `make typecheck`, covering tests pass; `make check`'s full tests and all
  22 cities' bike maps run beside this round.
- Seen in Chrome, Oakland: 360, 390 and 1280 px, no errors or sideways scrolling; map controls cover
  13.5% at 360 and 9.3% at 390. List, pop-up and shading agree on every street. Switching to Biking
  and back keeps `?view=streets`. Oakland's biking map is byte for byte as before.
- Settled: a corner crash counts for each street there, as in biking; 12th and East 12th Street are
  one street, as in the street model; brown as the walking map's own colour.

## Verdict, walking-streets-1, round 1

- Tree: 5b922280df0c6267c5f40397865c31c65aecd596
- No blocking findings. Traced pedestrian selection, city grouping, tie breaking, and the shared crash IDs used for shading and counts. Compared the biking template before and after the patch with both switch and language flags on and off. All four outputs were byte-identical. I did not rerun the browser checks, city builds or full test suite.
- WST-01 (confirmed, nonblocking), src/bike_safety_ca/report/walking.py:48–49. With only one qualifying street, the replacement drops the singular suffix logic and the heading reads “1 streets with the most recorded crashes”. Preserve the conditional suffix or use the table's count-last format.
- Verdict: accepted

## Outcome

Accepted in round 1. Full `make test`: 2,904 passed, 1 skipped. All 22 cities' bike maps match main's.
WST-01 left as it is: it shows only for a city with one qualifying street, and Oakland, the one city with a walking map, has ten.
