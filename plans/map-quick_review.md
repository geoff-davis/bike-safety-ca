# Review: map-quick

## Current state

- Status: accepted in loop `map-quick-2`, round 1 (the user allowed that loop 2026-12-30 22:12Z)
- Next action: the user merges, after pull request 627
- Base commit: `4000cf3` (`corner-popup-links`, pull request 627); snapshot: `/tmp/bsc-review/map-quick-r4/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-quick-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-map-quick`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex), pane `wF:p6`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-30T22:21:20Z`

## Handoff, round 1

- Tree: 4726c24a583318150cd69a67c64a7a8cbeccc250
- Tier: Standard
- Intended behavior and acceptance criteria (crash maps, biking and walking):
  1. On the published site a listed corner's card says "Worth looking at: ..." after "Most common", the same words as that corner's row on the city page, for the list the card is of; none there, no line. The site build hands it over (`worth_looking` in `site/build.py`, `worth` in `site/corner_links.py`).
  2. The Stand-out and Risky panels open with one line and the first ten rows. The longer explanation is folded under the list ("How this list is made"). Cautions (too few to be sure, changed corners still watched, missing records) stay in sight. On paper all of it is shown, as before.
  3. The tick for a street change on record is a small gray mark, explained in the key wherever one is drawn; a click on it opens that corner's pop-up, in the Stand-out view and on a ring over another view. On a phone the Stand-out view's tick takes a tap 44 px wide.
  4. "1 in area" reads "#1 in the wider area" (the rank among every intersection the model was fitted on, shown where it differs); "Both: 9" reads "On both lists: 9". The chip "Biking: bike crashes" shows on paper only: on screen the switch says it.
  5. The search box is wide enough for its hint.
  6. The choice of background map is in the header's Layers. At phone width it stays in the map's own layers button, and on a map with no Layers it stays on the map.
- Changed areas: `movement_map.html`, `fi.json`, `build.py`, `corner_links.py`, how-to and guide text, how-to and README pictures (made-up data), the demo map (rebuilt), tests.
- Verification: `make check` on the staged files: 3675 passed, 1 skipped. In Chrome, trial maps of Los Altos, Oakland and San Francisco at 390, 820 and 1280 px, both modes: no script error, no sideways scroll; every "Worth looking at" line equals its city page row on all twelve lists; ticks tapped at their own place open their own corner's card. Looked at: phone at 390 px, print preview (Stand-out and Risky), a shared link to a crash at 390 px. The tick check found that `route_links.TAGS` rewrote the line that kept a tick's ring, so a tick outside Stand-out did nothing; the ring is now named first, with a test.
- Settled decisions (do not re-report): the wording above; ten rows; the title line of the header is left for a later change, so at 1280 px the search box can still sit in the second row under a long title.
- Known limitations and out of scope: the new Finnish is not read by a Finnish speaker; all but item 1 show only once the maps are drawn again; the Recorded crashes panel, the header and the key's place are later pull requests.

## Verdict, map-quick-1, round 1

- Reviewer: bsc-reviewer-2
- Tree: 4726c24a583318150cd69a67c64a7a8cbeccc250
- MQ-01 (confirmed, blocking) — src/bike_safety_ca/report/movement_map.html:1494–1496. At zoom 15 with two 24 px radius Stand-out circles at (34.05, -118.05) and (34.05025, -118.0497), only the first noted, clicking the center of its tick opens the second corner. tickOpen searches all circles by distance minus radius. Give the tick's own key priority for a direct hit.
- MQ-02 (confirmed, blocking) — movement_map.html:2264,2307. With ?view=unusual&marks= and one noted corner, beforeprint keeps the tick but the paper key omits its explanation. mkAlso returns empty with no overlays. Include tickKey in this case.
- MQ-03 (confirmed, blocking) — src/bike_safety_ca/site/corner_links.py:51–52 and movement_map.html:1056–1073. On a map built without a mode switch, corner_links.add supplied with a matching page and unusual look entry produces the page link but no Worth looking at line on the Stand-out card. SIX is undefined without the switch. Preserve the original six-decimal mapping there too.
- MQ-04 (confirmed, blocking) — movement_map.html:1491. On a 390 px wide map in Stand-out with recorded crashes enabled at zoom 19, the tick hit box measures 20 px. The !dia condition removes the required 44 px target at diagram zoom.
- Verification: 447 focused tests passed. Reproduced all four cases in Chrome with synthetic offline maps.
- Verdict: changes required

## Handoff, round 2

- Tree: 5960fa3bd41a93d15f57368bf7e2ef8b465ace22
- MQ-01, confirmed and fixed: a tap on the tick itself (within 8 px of its middle) opens the tick's own corner; one beside it, in the 44 px target, still opens the stand-out corner whose circle is nearest.
- MQ-02, confirmed and fixed: with nothing else drawn, the paper key still explains the tick (`mkAlso`).
- MQ-03, confirmed and fixed: every map keeps its corners' six decimals (`SIX`), with the switch or without; `corner_links.py` needed no change.
- MQ-04, confirmed and fixed: the Stand-out view's tick is 44 px on a phone at diagram zoom too.
- Test: `test_a_tick_opens_its_own_corner_and_paper_explains_it` (MQ-01, 02, 03). Changed since round 1: `movement_map.html`, that test, the rebuilt demo map.
- Verification: `make lint`, `make typecheck`; `test_corner_links`, `test_movement_page`, `test_walking_map`, `test_map_languages`, `test_corner_card`, `test_changed_marks`, `test_route_links`, `test_site`: 683 passed.

## Verdict, map-quick-1, round 2

- Reviewer: bsc-reviewer-2
- Tree: 5960fa3bd41a93d15f57368bf7e2ef8b465ace22
- MQ-01 (confirmed, still blocking) — src/bike_safety_ca/report/movement_map.html:1491–1497. The original single-tick case passes. With both Stand-out corners noted, a tap directly on one visible tick can still open the other. On a 390 px map at zoom 15, no overlays, use two 24 px radius circles in this order, A/B (34.05, -118.05) then C/D (34.05, -118.0493). The 12 px ticks are 16 px apart. Chrome's document.elementFromPoint at A/B's tick center returns C/D's overlapping 44 px hit box. Clicking there opens C/D. The 8 px check considers only the event target. Resolve direct hits against all drawn tick centers before falling back to the ring or nearest circle. Test with the neighboring marker as the event target.
- MQ-02, MQ-03 and MQ-04 verified fixed in Chrome with synthetic offline maps. The printed key explains the lone tick, the card without a switch shows the supplied line, and the diagram zoom target measures 44 px.
- Verification: 448 focused tests passed.
- Verdict: changes required

## Handoff, round 3

- Tree: b3beed754b6699caca90a8522f93f1bc8587e3d4
- MQ-01, confirmed and fixed. Two causes: the check looked only at the tick that took the event, and Leaflet gives a small marker's own place as its click's `containerPoint`, so the finger's place was never used. `tickOpen` now asks the event itself where the tap was and opens the corner of the nearest drawn tick within 8 px (`ticks`), whichever marker took it; with none, the nearest stand-out circle; with none, the event's own corner.
- Test: `test_a_tick_opens_its_own_corner_and_paper_explains_it` taps each of two ticks 16 px apart by way of the other's marker, then beside both, with a misleading `containerPoint`. Changed since round 2: `tickOpen` and `ticks` in `movement_map.html`, that test, the rebuilt demo map.
- In Chrome at 390 px, zooms 13, 15 and 19, Oakland and San Francisco, both modes, Stand-out and recorded crashes: a click at the middle of each tick opened its own corner's card, 507 of 507. Left out: ticks covered by something else, and those within 3 px of another.
- Verification: `make check`: 3676 passed, 1 sk.

## Verdict, map-quick-1, round 3

- Reviewer: bsc-reviewer-2
- Tree: b3beed754b6699caca90a8522f93f1bc8587e3d4
- MQ-01 (confirmed, still blocking in the overlay) — src/bike_safety_ca/report/movement_map.html:1365–1367,1469,1491. The round 2 Stand-out reproduction now passes even when the neighboring marker receives the click. With the same two noted corners A/B (34.05, -118.05) then C/D (34.05, -118.0493), use Recorded crashes with Stand-out rings, 390 px map width, centered on A/B at zoom 15. At A/B's tick center Chrome returns two SVG ring paths above the tick span in elementsFromPoint. Clicking there opens C/D. The ticks are 16 px apart. Leaflet sets the marker's z-index from its vertical position (170 here), below the rings' SVG (200) in the same pane, so tickOpen never runs. Raising the marker above the SVG in the synthetic page made the same click open A/B. Keep the ticks above the rings across map positions, for example in a separate pane, and test the actual hit target.
- Verification: 448 focused tests passed. Reproduced in Chrome with synthetic offline maps.
- Verdict: changes required

Round 3 ends this loop. MQ-01 remains open pending the user's decision on another loop.

## Loop map-quick-2

- Loop ID and round: `map-quick-2`, round 1 of at most 3; same implementer, same reviewer (`bsc-reviewer-2`)
- Expires (UTC): `2026-12-30T23:12:51Z`

## Handoff, map-quick-2, round 1

- Tree: 85db65ff93e1e72c20fc90b50611e21211ad7da4
- MQ-01's last case, confirmed and fixed: tick markers now carry `zIndexOffset: 1e5`, so they lie above the rings and circles in the marker pane, whatever their place on the screen; `tickOpen` then resolves the tap as before. The base commit moved from 08d6f3c to 4000cf3, which adds only `plans/corner-links_review.md`.
- Changed since `map-quick-1` round 3: that option and its comment in `movement_map.html`, its test, the rebuilt demo map.
- Verification: `make check`: 3676 passed, 1 skipped. In Chrome at 390 px on trial maps of the three cities, both modes: with no pop-up open every tick was the top element at its middle, and 1,155 of 1,155 taps opened the tick's own corner (10 of 12 map and view sets; the last two, San Francisco walking, were checked only for the ticks being on top).
- Scope of this round: MQ-01's fix, and any regression it causes. Settled decisions stand.

## Verdict, map-quick-2, round 1

- Reviewer: bsc-reviewer-2
- Tree: 85db65ff93e1e72c20fc90b50611e21211ad7da4
- MQ-01 verified fixed. In Chrome on a synthetic 390 px map at zoom 15 with two ticks 16 px apart, each tick was above the SVG rings and opened its own corner in Recorded crashes. In Stand-out, tapping A/B still opened A/B when C/D's overlapping target received the event. The marks pane remains below pop-ups. No regression found in scope.
- Verification: 448 tests passed across two runs covering test_corner_links, test_movement_page, test_route_links and test_walking_map. All 17 changed files matched the staged diff's blob IDs.
- Verdict: accepted

## Handoff, map-quick-3, round 1

- Tree: 6b5c12da1a89b243d612fcffed81cff7fa196a41
- Snapshot: `/tmp/bsc-review/map-quick-r1/`; reviewer: `bsc-reviewer` (Codex); implementer: `bsc-implementer` (Claude), pane `wF:p9`; expires (UTC) `2026-12-31T01:21:58Z`; at most 3 rounds
- What this is: a check of a merge, not of the change again. Pull request 629 was accepted in the loop above. Pull requests squash-merge into main, so 629 has to be brought up to date once the one below it is in. This brings in main's commit 7809285, the publish log (plans/site.md alone).
- The staged diff is what the merge adds to the accepted branch. Please check that it adds nothing but that and loses nothing of the accepted change.
- Settled: the user asked for this merge on 2026-12-31 (UTC), and for updates from main between merges.

## Verdict, map-quick-3, round 1

- Reviewer: bsc-reviewer
- Tree: 6b5c12da1a89b243d612fcffed81cff7fa196a41
- Merge only. The staged diff was empty, so I independently computed the snapshot's Git tree ID and verified it matches the handoff. Omitting the review record and removing only the 2026-12-30 21:30 UTC publish entry from plans/site.md in memory reproduced the accepted tree 85db65ff93e1e72c20fc90b50611e21211ad7da4 exactly. No accepted work was lost or changed. No tests rerun for this documentation-only merge.
- Verdict: accepted
