# Review: corridor-rows

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `0945da4631676503fbcba993e13ebdc164cb6126`; snapshot: `/tmp/bsc-review/corridor-rows-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `corridor-rows-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-corridor-rows`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-14T04:26:55Z`

## Handoff, round 1

- Tree: `3741c9d58a83a6f32ada8790c8b6d9c2da260401`
- Tier: Standard
- Intended behavior and acceptance criteria (Geoff, 2026-12-14: separate links and stats for each corner of a street group):
  - facts: each corner of a corridor entry carries `figures` (`_one_corner`): bike crashes, serious or fatal, typical (text without "about "), and school trips a day where the corner's own walk/bike school trips reach KID_PEOPLE per mode (counted as `_school_facts` counts one corner). Per-corner ids `<entry>.corner.<i>.*`. Single-corner entries are unchanged. FORMAT unchanged (additive).
  - Full report and residents' report: a corridor shows its group counts and lead line, then "N corners, west to east." and a table, one row per corner in order along the street (`along`: by longitude where the corners spread more east–west, else north to south), each corner named by its cross street(s) (`cross`: the corridor's street part dropped, case-insensitively; whole name if no part matches) and linked to the crash map at that corner. A school-trips column only if any corner has one. Facts without per-corner figures fall back to the old "Corners: …" line.
  - The corridor's heading link (report and briefing) now frames all its corners (`stretch`: bbox centre, zoom from STRETCH_ZOOM by the larger spread), instead of the best corner at zoom 18. The picture still shows the best corner.
  - Briefing: one line "Corners at A, B and C (west to east)." under a corridor's heading.
  - CSS: `table.along` compact, auto width, numbers right-aligned, serious count red when above 0; print size 7.5pt.
- Changed areas: actions/facts.py (`_one_corner`, corridor entries), site/city_report.py (`view`/`crash_link` zoom arg, `_spread`, `along`, `stretch`, `cross`, `place_link`, `_corner_table`, `_brief_corners`, `_entry`, `_brief_place`), site/style.css, tests/test_actions.py. advocate_report uses cr._entry, so it gets the table.
- Verification: `make check` | staged tree | 1895 passed | none | bsc-implementer-5. Built the site from real data (not shared): per-corner crashes and typicals add up to the group's (Oakland Grand Avenue 8+8+5=21, 2.7+1.6+1.3=5.6). Looked at a group at 390 px, 1000 px and in print preview: table fits at 390 px with headers wrapping, rows readable; print fits one line per row.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | east–west vs north–south order | test_a_corridor_s_corners_in_order_along_its_street | caught | |
  | stretch zoom lookup | same test (zoom 15 at ~1.1 km) | caught a swapped tuple during dev | |
  | cross: drop / case / no match | same test | caught | |
  | per-corner sums equal group | test_a_corridor_lists_each_corner_with_its_own_counts | caught | |
  | table rows in along order, links per corner, briefing line | same test | caught | |
  | school column absent when no corner has trips | real SF build (Market Street) | probe | |
  | old facts without figures | not exercised by a test | not exercised | fallback line |

- Settled decisions (do not re-report): table rather than bullets (Geoff saw a mockup); order along the street, not by rank; the picture stays on the best corner; per-corner plan notes are out of scope (plan matching is per entry).
- Known limitations: `along` uses a straight axis, so a curving street may order oddly; "typical" per corner is the model's background count.

## Verdict, corridor-rows-1, round 1

- CRW-01 (confirmed, blocking) at `src/bike_safety_ca/site/city_report.py:105–112`. Every span above 2,400 m gets zoom 13, so the heading link can cut off both ends of a valid corridor on a phone. I passed ten Oak corners at latitude 37 and longitudes `-122 + i * 0.0085` for i from 0 through 9 through `choose` and `corridors`. The roughly 756 m gaps produce one group. At the returned zoom, its 0.0765° span projects to 445.6 CSS pixels (0.0765 × 256 × 2¹³ / 360), wider than the intended 390 px viewport. The map honors the supplied zoom. Continue reducing zoom for longer spans or calculate a fit from projected bounds with padding. Test a connected group beyond the last zoom threshold.
- All 27 targeted tests passed. I also verified the older facts fallback, the omitted school column without school counts, and a two-page synthetic briefing with ten groups of four corners.
- Verdict: changes required

## Handoff, round 2

- Tree: `81d0cee508c0fc021a07844f8cf5b5082633963f`
- CRW-01: `stretch` now fits the zoom from the projected span: the largest zoom (at most ZOOM, 18) at which the corners' spread is no more than STRETCH_PX (330 CSS px, a 390 px phone map less a margin), using 156,543.03 m a pixel at zoom 0 times cos(latitude). STRETCH_ZOOM is gone. A single spot (no spread) gets 18.
- Test: `test_a_long_corridor_s_link_still_frames_it_on_a_phone` (your ten-corner case: fits at the returned zoom and would not at one closer; one spot gives 18). The earlier 1.1 km case still gives 15.
- Checks: make lint, make typecheck, tests/test_actions.py (124 passed).

## Verdict, corridor-rows-1, round 2

- CRW-01 resolved. The ten-corner reproduction now opens at zoom 12 and spans about 223 CSS pixels. Verified the generated links for eight east–west and north–south groups of 3 to 40 corners against projected endpoint positions. All fit within 330 pixels. All 28 targeted tests passed, including the Chrome briefing print. No new findings.
- Verdict: accepted
