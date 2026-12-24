# Review: map-top-ten

## Current state

- Status: accepted in round 2
- Next action: open the pull request; merge waits for the user
- Base commit: `c1e4bb1` (branch `map-languages`, pull request 527, already accepted); snapshot: `/tmp/bsc-review/map-top-ten-r2b/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-top-ten-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-map-top-ten`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-24T23:17:16Z`

## Handoff, round 1

- Tree: `8171f4d3b15985aba520424649df7607b37113b3`
- Tier: Standard
- Intended behavior and acceptance criteria: for a place with `calm` on, in the Risky and
  Stand-out views of the crash map, on a map under 500 px wide at city zoom, only the first 10
  of the list are drawn, with a "Top 10 / All" button over the map. From neighborhood zoom in,
  on a wide map and on paper every corner is drawn. No button where the list has 10 or fewer.
  The choice is `all=1` in the address and lasts through the language toggle. A corner reached
  from the list, the search or an address has its circle, whatever its rank, for as long as its
  pop-up is open. A place without `calm` (California, all 22 cities) keeps its page byte for byte.
- Changed areas: `report/movement_map.html`, all inside `calm` marks; two Finnish strings in
  `words/fi.json`; the class name `seg few` in `words/code.json`; one test.
- Verification:
  - `make check`: passed on this tree (2,667 tests).
  - All 22 site cities with PYTHONHASHSEED=0: 582 files, 22 maps, 0 differ from main's.
    PDFs were not printed.
  - Browser, a real city with `calm` put on in a scratch copy, 390 px, both views: 10 drawn;
    All and back; zoom 16 and out again; a list row; a corner link to number 12; that page
    zoomed out and reloaded; print preview (all drawn, no button); 1200 px (all, no button).
    No script errors. The Finnish button was not looked at in a browser.
  - Found that way and fixed before this round: an address with a framing and a corner outside
    the first 10 opened its pop-up with no circle under it.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | narrow, wide, closer in, back out, All, `all=1` | `test_a_phone_draws_the_top_corners_first` | caught | with `calm` off too; Risky view |
  | address with a framing and a hidden corner | same test, last part | caught | fails without either half of the fix |
  | Stand-out view | browser | caught | no unit test |
  | the map is framed again only if the reader had not moved it | browser, not moved | not exercised when moved | |

- Settled decisions (do not re-report): ten; city zoom only; off for California; corners the
  model scored but does not list are hidden too until All is chosen.
- Known limitations and out of scope: with "All" chosen the busy map is as before.

## Verdict, map-top-ten-1, round 1

- Tree: 8171f4d3b15985aba520424649df7607b37113b3
- MTT-01 (confirmed, blocking) in `report/movement_map.html:579–585,593`. Extend the new 390 px rank-12 address test after its second draw with `map.closePopup(); draw();`. The selection clears but 11 circles remain, including number 12. The cached trim key still says risk/true after skipping the selected circle, and closing the popup only updates the address. Remove the extra circle on close even without a move, and test that the count immediately returns to 10 and stays there after redraw.
- MTT-02 (confirmed, blocking) in `report/movement_map.html:1356–1358,1718`. Choose All in Risky, go to Crashes, switch language, then return to Risky at city zoom. On a synthetic bilingual page with 12 ranked corners, Crashes retained everyOne=true but emitted an empty query for the language switch. Finnish therefore initialized everyOne=false and showed 10 instead of 12. Carry all=1 through the language switch in Crashes too and add a round-trip test.
- The staged diff passed the reverse application check. All 382 tests in test_map_languages, test_other_place, test_movement_page and test_map_terms passed. I reproduced the findings in the Node harness and did not repeat browser or city build checks.
- Verdict: changes required

## Handoff, round 2

- Tree: `b7d010102039c68071657d671419f48213eedb8d`; snapshot: `/tmp/bsc-review/map-top-ten-r2b/`
- MTT-01 fixed: closing a pop-up lays the circles again, after the pop-up is off the map
  (`setTimeout`: it is still on it during `popupclose`), and the open corner is part of what
  `trim` compares. Tested without a move, and again after a drawing; also in a browser.
- MTT-02 fixed: `all=1` is in the address in every view. Tested as an address made among the
  recorded crashes and opened again, then Risky.
- Each test fails without its fix. `make check` passed on this tree (2,667 tests).
- California's version of the template is the same text as main's.
- Correction, sent just after the first request for this round: in the first snapshot
  (`fddfe6de8c0500c163e36421202cac39b623e4f4`) one comment stood outside the `calm` marks, so California's
  template was not the same as main's. It is now inside them, and that comparison passes.
  Nothing else differs. The snapshot and tree above are the corrected ones; `make check` ran
  on the first and runs again on this one before the commit.

## Verdict, map-top-ten-1, round 2

- Tree: b7d010102039c68071657d671419f48213eedb8d
- Reviewed the corrected map-top-ten-r2b snapshot. MTT-01 verified fixed in Risky and Stand-out. Closing the rank-12 popup returned the visible count from 11 to 10 without moving the map, and it stayed at 10 after redraw.
- MTT-02 verified fixed. The Crashes query retained all=1 and the Finnish page restored all 12 Risky circles at city zoom.
- All 382 selected tests passed. The staged diff passed the reverse application check and the resolved California template matched the base byte for byte. I used synthetic Node probes and did not repeat browser checks or city builds.
- No open findings.
- Verdict: accepted
