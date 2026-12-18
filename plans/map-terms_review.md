# Review: map-terms (map part of #308)

The implementer and reviewer take turns appending; neither rewrites the other's text.

## Current state

- Status: ready for reviewer
- Base commit: `3131cd5` (main); snapshot: `/tmp/bsc-review/map-terms-r1/`
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-terms-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-map-terms`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-13T01:35Z`

## Handoff, round 1

- Tree: `92e611d1a33e5a758a870b5655323e3671560732`
- Tier: Standard
- Intended behavior (issue #308, the crash map's part; the city page's wording is another lane, and the model is unchanged):
  - Time bases: crash counts cover the ranking's years (2015–2026, 12 years) while estimates are per 10 years. `BASES()` says so, and by what factor, in the Risky list's foot and in the printed Risky key, only when the years are known and not ten. A ranked corner's pop-up gives the estimate also over the count's years ("That is about 4.3 over 2015–2026, the years of the count."), from `ranking.why_lines(row, years, same=True)`, a new `wl` field of each ranked marker. `w` (the city page's words, via `why`) is unchanged: `why` is now `" ".join(why_lines(row, years))`.
  - Definitions: `RISKDEF` and `STANDDEF`, one line each, at the head of the Risky list, the Stand-out list, both printed keys and the view buttons' help (`TIPS.views`, replacing the two older sentences). Risky avoids per-trip risk and forecast readings.
  - Pop-ups at 390 px: a ranked corner's pop-up is a muted line "Rank 1 of the model's top 20 · 11 in the wider area", the name in bold with its city-line tag, then one line each for the roads, the crashes recorded, the estimate, and why the estimate tops the count (`.pl` lines). A stand-out corner's pop-up: "Stand-out corner 1 of 11", the name and tag, then its record, what its crashes share, and its risky rank, a line each. An unranked circle's pop-up keeps its one sentence. Old data without `wl` falls back to `w` as one line.
- Changed: `ranking.py` (why_lines, markers' `wl`); `movement_map.html`; tests (`test_report_ranking.py` for `wl` and the same-years sentence; `test_movement_page.py`: a new test for BASES/definitions/pop-up lines, and expected pop-up strings updated from "Rank 1: C / D" and "1. A / B" to the new first lines, which is the change asked for).
- Verification: `make check` 1855 passed. Headless Chrome on the built Los Altos map with this diff (`wl` simulated by splitting `w`, as the built page predates it): 390 px Risky pop-up for corner 1 and Stand-out pop-up for corner 1 read as separate lines; desktop 1280 Risky list shows the definition at its head and the time-base sentence in its foot; print layout of the Risky view fits one sheet with the definition and time-base lines in the key. A shared link to a corner opens the same pop-up (covered by the address tests, whose expected first lines changed).
- Settled decisions: keep the names "Risky" and "Stand-out" with a one-line definition each (Geoff, 2026-12-12). No change to the model or to the city page's text here.

## Verdict, map-terms-1, round 1

- No blocking findings. All 342 tests in test_report_ranking.py and test_movement_page.py passed.
- Checked a synthetic shared Risky link at 390 × 844 in Chromium. The rank, city-line tag and separate lines showed 3 recorded, about 3.6 per 10 years and about 4.3 over 2015–2026. Longer explanations scroll inside the pop-up. The printed key and table both gave the 1.2 multiplier, with the key and map together on page 1.
- Verdict: accepted
