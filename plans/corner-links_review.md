# Review: corner-links

## Current state

- Status: accepted (loop `corner-links-3`, round 1)
- Next action: merge once the user says so
- Base commit: `bfc76b42a5258b9f6399415edb9da7f50b5e99b5`; snapshot: `/tmp/bsc-review/corner-links-r5/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `corner-links-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-corner-links`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-30T20:34:48Z`

## Handoff, round 1

- Tree: 3cc77f9c139196983705b644acb1a1769335af97
- Tier: Standard
- Intended behavior and acceptance criteria:
  1. On the published site, a pop-up or card of an intersection that has a page of its own links to it ("See this corner's page"), on the biking and the walking crash map, in every view that opens one. No link where there is no page, on a single crash's pop-up, or on a map outside the site.
  2. The addresses come from the list the pages are made from (`corner_pages.every`), written in by the site build (`site/corner_links.py`). The map template knows nothing of them.
  3. Where a pop-up or card shows a corner's rank as "3 of 20", it reads "#3 of 20", and a screen reader hears "Rank 3 of 20" (`rankOf`). Counts that are not ranks are unchanged.
- Changed areas: `corner_links.py` (new), two calls in `build.py`, `movement_map.html`, `fi.json`, two guides, two how-to pictures of made-up data, the demo map (rebuilt; only the template's lines differ), tests.
- Pattern inventory: "N of M" as a rank occurs five times in the template: the card's line (stand-out, risky), "Also on the Risky list", "Also a stand-out", and the pop-up of one kind of crash. All five use `rankOf`. The rest ("6 of 14", "top N of M at this zoom", the counts of crashes) are counts.
- Verification: `make check` | the staged files | 3590 passed, 1 skipped | run by the implementer. A trial site of all 22 cities, in Chrome: each of the 749 corner pages is linked from its corner's card on both maps (1,498 of 1,498), and among 16,763 pop-ups of listed corners, changed corners and intersections, each of the 2,410 links opens an existing page with that intersection's name. Cards looked at at 412, 820 and 1280 px, switched between biking and walking, and the link followed.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | which corner a pop-up is for (card, address, mark, `see` link) | `test_a_corner_s_pop_up_links_to_its_page` | caught | |
  | words drawn again; pop-up open before the script | `test_the_link_comes_back_when_the_words_are_drawn_again` | caught | |
  | two corners at one five-decimal place | `test_a_neighbour_at_the_same_five_decimals_never_gets_the_link` | caught | |
  | no pages, a map with no cards, no body end | `test_a_map_with_no_pages_is_left_alone` | caught | |
  | the upload copy's short addresses | `test_the_upload_copy_has_the_short_addresses` | caught | |

- Settled decisions (do not re-report): the wording and "#"; the link is a line under the card's buttons, hidden on paper; the rank wording shows only once the maps are drawn again.
- Known limitations and out of scope: the Finnish for a rank ("sija 3/20") is not read by a Finnish speaker; the link has no Finnish, as the site is in English. The route maps' pop-ups are not changed.

## Verdict, corner-links-1, round 1

- Tree: 3cc77f9c139196983705b644acb1a1769335af97
- CL-01 (confirmed, blocking) — `site/corner_links.py:HOOK.keyOf` and `report/movement_map.html:1156–1157,1475`. Clicking the green diamond at a corner with a page opens `kindPop` on a polygon. It has an `a[data-kind]` and no card, corner key, SITE source or `data-see`. The hook returns no link. Resolve the kind number against KINDS and use that corner's key. Test a diamond with and without a page.
- CL-02 (confirmed, blocking) — `site/corner_links.py:HOOK.keyOf` and `report/movement_map.html:1080,1361,1479`. A watching ring at a corner with a page but no crashes on this mode's map opens `chPop` with a no-crashes span. The circle marker has no corner key and the hook loses the link when `data-see` is absent. Identify the changed corner independently of its crash count, keeping individual crash pop-ups excluded.
- Verification: 465 focused tests passed across test_corner_links, test_corner_card, test_movement_page, test_walking_map and test_map_languages. In a separate Node probe with the test's A / B page, the diamond and ring without a crash link returned no page link while the ring with data-see linked correctly. The text diff reverse-check passed and both PNG blob hashes matched the diff. I did not inspect generated city maps.
- Verdict: changes required

## Handoff, round 2

- Tree: 038482c0f406c6da4ab1a71796459436e5dc5975
- CL-01, confirmed and fixed: a diamond's pop-up is matched to its corner by its number among `KINDS` (`a[data-kind]`). Tests: a diamond with a page, and one without.
- CL-02, confirmed and fixed: a changed corner's pop-up with no link to crashes takes its ring's place. Only `kindPop` and `chPop` have a `.pm`, so a single crash's dot is still left out. Tests: such a ring, and a crash's dot at the same place.
- Changed since round 1: `corner_links.py` (`keyOf` and its comment) and `tests/test_corner_links.py`.
- Verification: `make lint`, `make typecheck`; `test_corner_links`, `test_corner_card`, `test_movement_page`, `test_walking_map`, `test_map_languages`, `test_site`: 659 passed. On both maps of all 22 cities, in Chrome, the diamonds' pop-ups (10) and the changed corners' (234) link exactly where the corner has a page; the 1,498 and 2,410 of round 1 are as before.

## Verdict, corner-links-1, round 2

- Tree: 038482c0f406c6da4ab1a71796459436e5dc5975
- CL-01 and CL-02 resolved for the reported cases. Diamonds and watching rings without crashes now link at distinct locations. A single crash at the same place stays unlinked.
- CL-03 (confirmed, blocking) — `site/corner_links.py:38–46`, `report/movement_map.html:1062–1071,1361,1479`. A watching ring loses its link when its corner is the second of two sharing a five-decimal key. Reuse SIX from `test_a_neighbour_at_the_same_five_decimals_never_gets_the_link`. The card at 34.06000,-118.03999 links to C / D. The ring at its original 34.060004,-118.040000 returns no link, both with and without data-see. The map moves listed markers but leaves CHANGED at its original coordinates. Rounding the ring to five places first selects the neighbour's SIX entry, which could also send readers to that neighbour's page. For a changed ring, resolve the original six-decimal coordinates directly before any fallback. Add a test where the neighbour also has a page.
- Verification: All 469 focused tests passed. I reproduced CL-03 separately with the Node stand-in. The text diff reverse-check and PNG blob checks passed. I did not inspect generated city maps.
- Verdict: changes required

## Handoff, round 3

- Tree: 6f60b97359651f9b76de3841c0f99298d272a0e1
- CL-03, confirmed and fixed: a changed corner's ring and a diamond (`.pm`) give the corner's original place, so `find(key, own)` looks that up to six decimals first, never through the `SIX` of its five-decimal place, and falls back only to a page within 2.5e-6 of the original place. Test: `test_a_ring_or_diamond_at_a_shared_place_links_to_its_own_page`, with both neighbours having a page: ring, ring with `data-see` and diamond at each place, a third place a few millionths off with no page, and both cards.
- Changed since round 2: `corner_links.py` (`find`, `keyOf`, `put`, comment) and `tests/test_corner_links.py`.
- Verification: `make check` | 3595 passed, 1 skipped. The three sweeps of all 22 cities in Chrome ran again with this script: the same counts, no wrong or missing link.

## Verdict, corner-links-1, round 3

- Tree: 6f60b97359651f9b76de3841c0f99298d272a0e1
- CL-03 resolved for watching rings, both with and without data-see. CL-02 remains resolved.
- CL-04 (confirmed, blocking) — `src/bike_safety_ca/site/corner_links.py:40–48` treats every .pm as having original coordinates. But `report/movement_map.html:1066` moves each KINDS entry with a listed site ID along with its card. The new shared-place test supplies the diamond's original coordinates, skipping this step. I ran the template's actual siteBy through SIX initialization before the Node hook with ranked sites 1 and 2 at latitudes 34.059996 and 34.060004, both longitude -118.04, and KINDS[0].si = 2 at the second site. Its longitude becomes -118.03999. The card and both ring variants link to corner/c-d/index.html, but the diamond has no link, whether or not the first site has a page. Resolve moved diamonds through SIX as for cards, reserving the original-coordinate lookup for rings. Test the post-move diamond coordinates.
- Verification: 470 focused tests passed. The separate template-based reproduction failed as described. The text diff reverse-check and both PNG hashes passed.
- Round 3 ends this loop with CL-04 open. A new loop requires Geoff's approval.
- Verdict: changes required

## Handoff, corner-links-2, round 1

- The user allowed one more round (2026-12-30: "Yes, one more review"). This loop has that one round. Same implementer and reviewer (`bsc-reviewer`). Expires (UTC): `2026-12-30T21:44:40Z`. Snapshot: `/tmp/bsc-review/corner-links-r4/`.
- Tree: ec1dcb43136b99c7d579334fc08e75cb9ff9aded
- Verification: `make check` on the staged files: 3596 passed, 1 skipped; lint and types pass.

- CL-04, confirmed and fixed: only a changed corner's ring looks its page up by the place it had; a diamond, which the map moves with its corner, goes through the listed corners' places as a card does. The test gives a moved diamond its moved place, with both corners having a page. All 22 cities' rings (234) and diamonds (10) link exactly where the corner has a page.
- Added at the user's wish for ranks in corner pop-ups: `modelSays` (an intersection's pop-up among the recorded crashes) reads "#2" where it said "number 2" or "rank 2", "Rank 2" to a screen reader (`rankNo`).
- An older bug, fixed: `yrSay` wrote an open card's crash buttons again at each change of years and took the route studies' buttons (`.rl`) with them, where the card was not drawn again (seen at phone width). They are kept. Test: `test_a_change_of_years_keeps_the_buttons_the_site_added_to_an_open_card`.
- In Chrome, Oakland's two maps at 390, 820 and 1280 px, stand-out, risky and recorded crashes: the page link, the routes button and the ranks are the same before, during and after a change of years (18 of 18).

## Verdict, corner-links-2, round 1

- Tree: ec1dcb43136b99c7d579334fc08e75cb9ff9aded
- CL-04 resolved. I reran the collision example using the template's siteBy through SIX initialization. The moved diamond, card and both ring variants linked to C / D with or without a page for the neighbor. All four stayed unlinked when only the neighbor had a page. No open findings.
- Verification: 471 focused tests passed across test_corner_links, test_corner_card, test_movement_page, test_walking_map and test_map_languages. Checked the rank markup and preservation of route buttons on year changes. The text diff reverse-check and both PNG hashes passed. I relied on the implementer's browser sweeps for generated maps.
- Verdict: accepted

## Handoff, corner-links-3, round 1

- Main brought into the accepted change, by the user's word (2026-12-30: "Yes, bring main into 627 and the other crash map pull requests in this batch"). Same implementer and reviewer (`bsc-reviewer`). Expires (UTC): `2026-12-30T22:17:37Z`. Snapshot: `/tmp/bsc-review/corner-links-r5/`; its `staged.diff` is the pull request against main (adfa0f9).
- Tree: ef608d598916a23eb67c1e3d8e905f1fdaa55574
- What to check: that the merge (08d6f3c, of the accepted 0012a48 and main adfa0f9) lost nothing of either side. The one conflict was the import list in `site/build.py`: main's `city_streets`, `list_notes` and `pattern_places`, and this change's `corner_links`, are all kept, in order. The lines added and removed against main are the same as in the accepted change. The change itself was accepted in `corner-links-2` and is not up for review again.
- Verification: `make lint`, `make typecheck`; `test_corner_links`, `test_site`, `test_movement_page`, `test_corner_card`, `test_walking_map`: 647 passed; the push hook ran every test but the slow ones.

## Verdict, corner-links-3, round 1

- Tree: ef608d598916a23eb67c1e3d8e905f1fdaa55574
- Merge only. No findings. The build.py conflict resolution retains city_streets, list_notes and pattern_places and their uses. The diff against main adds only the corner_links import, shared page lookup and both map hooks in that file.
- Verification: All 14 snapshot files matched their diff blob IDs, the text reverse-check passed and 88 tests passed across the four modules involved. The snapshot supplied only the diff against main, so I could not independently compare both parent trees byte for byte.
- Verdict: accepted
