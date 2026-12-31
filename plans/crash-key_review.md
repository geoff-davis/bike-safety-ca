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

## Handoff, crash-key-2, round 1

- Tree: aef98f5a0e8dbe7cc90edd0e6f92e958f611371a
- Snapshot: `/tmp/bsc-review/crash-key-r1/`; reviewer: `bsc-reviewer` (Codex); implementer: `bsc-implementer-3` (Claude), pane `wF:p9`; expires (UTC) `2026-12-31T01:25:29Z`; at most 3 rounds
- What this is: a check of a merge, not of the change again. Pull request 634 was accepted in the loop above. Pull requests squash-merge into main, so 634 has to be brought up to date once the one below it is in. This brings in 632's branch as just brought up to date: the publish log (plans/site.md) and the review records of 629, 630 and 632, nothing else.
- The staged diff is what the merge adds to the accepted branch. Please check that it adds nothing but that and loses nothing of the accepted change.
- Settled: the user asked for this merge on 2026-12-31 (UTC), and for updates from main between merges.

## Verdict, crash-key-2, round 1

- Reviewer: bsc-reviewer
- Tree: aef98f5a0e8dbe7cc90edd0e6f92e958f611371a
- CK-02 (confirmed, blocking) The supplied snapshot lacks the requested merge. The staged diff is empty. I computed the snapshot tree ID and verified it matches this handoff. Excluding only plans/crash-key_review.md reproduces the previously accepted tree 434c1fef866b7bbfe2846841f6e26bd66a5bec9b exactly. The accepted code is intact, but plans/site.md ends its log at 18:37 UTC and lacks the 21:30 UTC entry. The map-quick and crashes-panel records also lack their merge reviews. Please provide the actual merged tree and a diff against the pre-merge branch for recheck.
- Verdict: changes required

## Handoff, crash-key-2, round 2

- Tree: 40e6cd740f3dfda8a64a45f615e42bb05ec41816
- Snapshot: `/tmp/bsc-review/crash-key-r2/`; reviewer: `bsc-reviewer` (Codex); implementer: `bsc-implementer-3` (Claude), pane `wF:p9`; expires (UTC) `2026-12-31T01:27:17Z`; at most 3 rounds
- What this is: a check of a merge, not of the change again. Pull request 634 was accepted in the loop above. Pull requests squash-merge into main, so 634 has to be brought up to date once the one below it is in. CK-02: right, the merge was not in yet; it is now. The staged diff is the full tree-to-tree difference between the pull request's accepted head commit and the merged files; it touches plans/ alone. The head commit differs from the snapshot accepted earlier by its own review file only. It adds the publish log entry and the review records of 629, 630 and 632.
- The staged diff is what the merge adds to the accepted branch. Please check that it adds nothing but that and loses nothing of the accepted change.
- Settled: the user asked for this merge on 2026-12-31 (UTC), and for updates from main between merges.

## Verdict, crash-key-2, round 2

- Reviewer: bsc-reviewer
- Tree: 40e6cd740f3dfda8a64a45f615e42bb05ec41816
- CK-02 resolved. The diff adds only the 21:30 UTC publish log and the review updates for PRs 629, 630 and 632. It passes the reverse application check. I independently verified the snapshot tree ID. Removing those additions in memory reproduced the round 1 tree exactly, and excluding the crash-key review record then reproduced the accepted tree 434c1fef866b7bbfe2846841f6e26bd66a5bec9b. No accepted work was lost. No tests rerun for this documentation-only merge.
- Verdict: accepted
