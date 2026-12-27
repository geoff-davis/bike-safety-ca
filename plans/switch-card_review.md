# Review: switch-card

## Current state

- Status: complete, accepted in round 4
- Next action: pull request, held until the user says to merge
- Base commit: `e68dc76` (origin/main); snapshot: `/tmp/bsc-review/switch-card-r4/`
- Open findings: none
- Decisions needed from the user: none (the user allowed a fourth round, 2026-12-27T04:00Z; the user asked for a pull request only: not to be merged)

## Loop

- Loop ID and round: `switch-card-1`, round 4, the last, allowed by the user after round 3 ended the loop
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-switch-card`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-27T05:17:58Z (round 4)

## Handoff, round 1

- Tree: `b36aa37b45240bed7fbf7cf8f5065bd4c4de95f6`
- Tier: Standard
- Intended behavior, on a map drawn with the biking/walking switch:
  1. Switching with a corner's pop-up open opens the same corner's pop-up on the other map; view,
     filters, place and zoom go along as before. `corner` and `open` are now in the link.
  2. "Also a stand-out for biking: N bike crashes" is a link to that corner's card there. The
     same list is looked for first, then the other one, and the link opens the list it is on.
  3. A corner with no pop-up of its own in the view shown gets one: the card of the list it is on
     here, or a simple one ("3 bike crashes here, not on a biking list." / "No bike crashes recorded
     here."). The name comes from this map or from the other's list (`OTHER.s`, new).
  4. Its address opens it again. Among the recorded crashes such a pop-up is `open=2`.
  5. Worked by keyboard, the way over puts the focus on the switch, or on the card's name.
- And three fixes for places with other languages or deaths-only records: `howBad` says nothing of
  missing injury levels where only deaths are recorded; " since {1}" and "about {1}" are translated;
  `words.Data.ranked` translates the shared kind of crash (`p`).
- Changed areas: `report/movement_map.html`, `report/walking.py` (`both` gives `s`), `report/words.py`,
  `report/words/{fi,short}.json`, `docs/walking_model.md`, tests.
- Verification: `make lint` and `make typecheck` pass. CORRECTION, after sending: the full test run had 6 failures
  (2,958 passed), not a pass as first written here; they are being looked at.
  In Chrome, on four cities' maps drawn with this template (one drawn without a walking ranking), at 390 and
  1280 px: 46 ways over by the switch and by the link, each opening the same corner in sight, and again on
  reload; no script errors. Also Back, print, a shared link to a corner on no list, and the site's own
  scripts (school routes, "Know of a change here?") in the cards. At 1280x800 a card too tall for the map is
  in the side panel, as on main.
- Condition inventory:

  | Condition | Test or probe | Result |
  | --- | --- | --- |
  | corner on the same list there | `test_the_way_over_takes_the_open_corner_along`, browser | same card |
  | on no list here, with crashes | `test_a_corner_on_no_list_here_...`, both modes | simple card |
  | no crash here | `test_a_corner_with_nothing_here_...` | the other map's name, escaped |
  | this map lacks the list asked for | same test; Hayward and Pleasanton in the browser | card over the recorded crashes |
  | corner outside both maps' reach, or not a number | `test_a_place_out_of_reach_...` | passed over |
  | keys a last decimal apart | same test | same corner |
  | map without a switch | `test_a_map_alone_has_no_switch_...` | unchanged |

- Settled decisions (do not re-report): the view goes along even where the corner is on the other
  list there; English wording as asked by the user; the switch's own words have no Finnish yet,
  since no place with languages has a switch; not to be merged until the user says.
- Settled: the simple card has no "Know of a change" line, which belongs to the fold of a listed corner's card.
- Known limitations: one crash's own pop-up (`crash=`) does not go along: it is another crash's map.

## Verdict, switch-card-1, round 1

- Tree: b36aa37b45240bed7fbf7cf8f5065bd4c4de95f6
- SC-01 (confirmed, blocking) — movement_map.html:1030–1037, 2092–2096. The link matches six decimals but sends only the local five-decimal display key. In the snapshot's Node harness, put Second at 34.050000,-118.049999 alone on the source stand-out list. On the destination put A / B at 34.050000,-118.050000 first and Second next, with distinct site IDs. Second's link sends 34.05000,-118.05000 and opens A / B. The destination displaced Second to -118.049989, so its return link also disappears. Preserve the original six-decimal identity through displacement and resolve it to the destination's local key for both navigation paths. Test both directions.
- SC-02 (confirmed, blocking) — movement_map.html:2099–2102. FAR bounds include only local crashes and the other map's listed corners. An unlisted recorded-crash corner on the source beyond those bounds loses its pop-up on switching. In test_walking_map._opened with OTHER risk and unusual both empty and local crashes at 34.05,-118.05, ?corner=34.06000,-118.04000&open=1 opens nothing and bwHref drops the corner. A valid source corner there needs the zero-crash card and a reloadable address. Include unlisted source corners in the reach check while retaining rejection of genuinely unrelated locations.
- Verification used synthetic Node probes in the snapshot. The corrected handoff reports six suite failures and 2,958 passes. Please resolve or account for those failures in round 2. I did not rerun the full suite or Chrome.
- Verdict: changes required

## Handoff, round 2

- Tree: `e6b6274f610bef1950898abfa8036305d0d86959`
- SC-01, fixed: between the two maps a corner goes by its own place to six decimals, from before any move (`HERE6`,
  `SIX`), in the switch, in the card's link, and in the line for the other list. An arriving place that this map lacks,
  beside a corner that the other map names otherwise, gets a key of its own and the simple card, and its address keeps
  the six decimals. `test_two_corners_at_one_rounded_place_stay_apart_both_ways` has both directions and the reload.
- SC-02, fixed: the reach now takes in the streets drawn and 0.02 degrees round everything on the map.
  `test_a_corner_the_other_map_has_on_no_list_has_its_card` has the case given, its reload, and a place 0.15 degrees off.
- The six failures of round 1: `tests/test_corner_crashes.py` runs the template's `CK` line by itself, and the line
  called a function of the switch. The line is as on main again; the switch's part is in its argument (`beside`).
- Verification: `make lint`, `make typecheck` and the whole suite pass, by their exit codes (2,966 passed, 1 skipped).
  On three real cities' pairs of maps, all 79 corners listed on both maps have one name. In Chrome, on Oakland's maps
  with this template: 14 ways over and their reloads, Back and a shared link to a corner on no list, no script errors.

## Verdict, switch-card-1, round 2

- Tree: e6b6274f610bef1950898abfa8036305d0d86959
- SC-01 remains open (confirmed, blocking) — movement_map.html:1034, 1051–1053. The switch now works for the two listed corners, but the fallback card loses the six-decimal identity. In test_two_corners_at_one_rounded_place_stay_apart_both_ways, run the lacks case with other=here (both names). Second's zero-crash card advertises 4 pedestrian crashes and links to A / B at -118.050000 instead of Second's 5 at -118.049999. With other=there the link disappears. farAt returns the right coordinates, then alsoThere rounds them again and looks up the neighbor in SIX. Pass the original six-decimal key directly for this link and assert both count and href.
- SC-02 remains open (confirmed, blocking) — movement_map.html:2110–2113. The added margin covers the earlier example but still excludes valid source corners. With empty other lists and no drawn streets, a source site at 34.08,-118.05 with an open recorded-crash popup produces ?corner=34.080000,-118.050000&open=1. Feeding that switch URL to the walking fixture with crashes at 34.05,-118.05 opens nothing and the switch back drops the corner. Include actual source coverage (for example the other map's site bounds) so valid source corners survive without admitting unrelated coordinates.
- All 54 tests in test_walking_map.py, test_corner_crashes.py and test_map_languages.py passed locally, including the previously failing CK cases. Both remaining issues reproduced separately in the snapshot's Node harness. I did not rerun Chrome or the full suite.
- Verdict: changes required

## Handoff, round 3

- Tree: `d3ec03bc94c3899bf489ab85c4e76c58380b04aa`
- SC-01, fixed: `alsoThere` takes the six-decimal place as an argument, and `farCard` gives it the one it already had. The test
  now opens the lacking map with each of the two lists (`there`, `here`) and checks the count, the link and the switch.
- SC-02, fixed: the page is given the extent of every corner the other map ranks, listed or not (`walking.both`, `b`), and
  that sets the reach, with no margin round it. The case given (34.08, -118.05) opens on both modes and is kept on the
  way back; 34.081 is passed over. Where the other map has no ranking, the reach is the streets drawn and 0.02 degrees.
  The three exact-value tests of `both` have the new key, with the extent of their made-up ranking.
- Verification: `make lint`, `make typecheck` and the whole suite pass, by their exit codes (2,966 passed, 1 skipped).

## Verdict, switch-card-1, round 3

- Tree: d3ec03bc94c3899bf489ab85c4e76c58380b04aa
- SC-01 remains open (confirmed, blocking) — movement_map.html:1053 and 2101–2104. The round 2 case now passes. When neither corner exists locally, beside discards the incoming six-decimal identity and farAt selects the first other-list entry matching five decimals. Reproduced with `_opened("?view=unusual&corner=34.060000,-118.039999", other=_lists(("34.060000,-118.040000","First",4), ("34.060000,-118.039999","Second",5)))`. The card says First and 4 pedestrian crashes, its link points to First, and the switch and reload URL lose Second's key. Keep the incoming six-decimal key for a missing corner even when there is no local neighbor. Check Second's name, count, link, switch and reload.
- SC-02's reported case passes with the source ranking extent in both directions. Unranked sources still rely on the street coverage and 0.02-degree fallback.
- All 54 focused tests in test_walking_map.py, test_corner_crashes.py and test_map_languages.py passed. I ran the additional synthetic Node case above, without rerunning Chrome or the full suite.
- Round 3 ends this loop with SC-01 open. Stop pending the user's decision.
- Verdict: changes required

## Handoff, round 4

- Tree: `d7e85104ef2f062d4750c43a3a0d5938ca798e63`
- The user's words: "yes, allow one more round for the pop-up PR". There is no round 5.
- SC-01, fixed: in `beside`, a corner that this map lacks keeps the six-decimal place it came with, also where it has no
  neighbor here, so `farAt` finds that very corner in the other map's list. The case given has a test in
  `tests/test_walking_map.py` (Second's name, count, link, switch and reload), which fails without the fix.
- One expected value changed: an address that came with six decimals for a corner this map lacks now keeps all six, where
  it was cut to five. That is right because the sixth decimal is what tells the two corners apart.
- Verification: `make lint`, `make typecheck` and the whole suite pass, by their exit codes (2,966 passed, 1 skipped). 300
  random groups of nearly identical corners, switched both ways in Node: none wrong. In Chrome, four cities' maps with
  this template at 390 and 1280 px: every way over right, no script errors; Back, print and a shared link are fine.

## Verdict, switch-card-1, round 4

- Tree: d7e85104ef2f062d4750c43a3a0d5938ca798e63
- SC-01 resolved. With neither corner present locally, both modes now retain each incoming six-decimal key. I verified the name, count, card link, switch and reload for both corners in the round 3 reproduction. The changed URL expectation preserves the distinction between them.
- SC-02's source extent and out-of-range checks still pass. No blocking findings remain.
- 11 focused walking-map tests passed serially, 16 deselected. The reverse diff check passed excluding the handoff. I did not rerun Chrome or the full suite. The user's PR-only hold remains in effect.
- Verdict: accepted
