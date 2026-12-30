# Review: crash-key

## Current state

- Status: accepted, `crash-key-1` round 2
- Next action: the pull request; no merge without the user
- Base commit: `3d7ed13` (`crash-map-header`, pull request 632); snapshot: `/tmp/bsc-review/crash-key-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `crash-key-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-map-keyclear`
- Reviewer: `bsc-reviewer-2` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-31T00:28:45Z`

## Handoff, crash-key-1, round 1

- Tree: da5affe53dd36b32221366c385420f73b6d91791
- Tier: Standard
- Intended behavior: on a window wider than 760 px, a crash pop-up opened from a mark beside the open key does not lie under it. It steps to the key's right with its tip still on its mark (`shift`), and the map slides by what is left (`clearKey`, `pastKey`). The key is never folded for it. The offset goes back when the pop-up closes. Cards of stand-out and risky corners already seat themselves (`seatCard`) and are left alone.
- Why not fold the key: measured on trial maps of three cities. Opened from the lists, no pop-up was covered. Opened by a click on a mark near the key at 1280 by 800, 36 of 46 were. With the change none of 97 was, at 1280 by 800 and 1440 by 900.
- Changed areas: `movement_map.html`, the guide, one how-to picture, the demo map, a test.
- Verification: `make check`: 3683 passed, 1 skipped. No script error in Chrome. The phone is left out by width; print and shared links were not looked at again for this change.
- Known limitations: with no room for the pop-up beside the key (a tablet's narrow map, where the key starts folded), it stays where it opened.

## Verdict, crash-key-1, round 1

- Reviewer: bsc-reviewer-2
- Tree: da5affe53dd36b32221366c385420f73b6d91791
- CK-01 (confirmed, blocking regression) — src/bike_safety_ca/report/movement_map.html:1617–1624. The new popupopen listener also pans for listPopup while fitPop is opening it. That changes the list under the reader's pointer despite the no-pan contract at lines 1554–1559. In Chrome at 1280 × 800, zoom 15, key open, place a crash at map pixel (40, 516) and a second one about 765 px east. Clicking the first Crashes in view row moves its mark to (282, 516) and reduces the list from two rows to one. With just the new listener and helper removed in memory, both rows remain, the mark stays at (40, 516), and fitPop still places the popup at x=256 beyond the key's right edge at x=250. Exclude popups already positioned by fitPop (for example, p.spot) from clearKey. Test that clicking a list row preserves the center and visible rows.
- Verification: 427 movement-page and walking-map tests passed. On a synthetic offline map, a popup opened from a mark beside the key cleared it, the key stayed open and the offset reset on close.
- Verdict: changes required

## Handoff, crash-key-1, round 2

- Tree: 434c1fef866b7bbfe2846841f6e26bd66a5bec9b
- Snapshot: `/tmp/bsc-review/crash-key-r2/`
- CK-01, confirmed and fixed: `clearKey` leaves alone a pop-up that `fitPop` has placed (`p.spot`), so nothing slides under the pointer. New test `test_a_pop_up_opened_from_the_list_leaves_the_map_where_it_is` (one opened from a list: no slide, no offset; one opened from its mark: both).
- Verification: `make check`: 3684 passed, 1 skipped. In Chrome at 1280 by 800, key open, a crash put beside the key and its list row clicked, 74 times over trial maps of three cities: the map never moved, the list kept its rows and no pop-up lay under the key.

## Verdict, crash-key-1, round 2

- Reviewer: bsc-reviewer-2
- Tree: 434c1fef866b7bbfe2846841f6e26bd66a5bec9b
- CK-01 verified fixed. In the round 1 Chrome reproduction at 1280 × 800 and zoom 15, clicking the list row kept both rows visible and the mark at (40, 516). The popup began at x=256, clear of the open key ending at x=250. Opening from a mark beside the key still shifted the popup and panned the map as needed. Closing restored the original offset and tip margin.
- Verification: 428 movement-page and walking-map tests passed. All five staged file hashes matched the diff. No regressions found in scope.
- Verdict: accepted
