# Review: a listed corner's crashes are its intersection's

- Loop: corner-crashes-1. Reviewer: bsc-reviewer. Implementer: bsc-implementer (pane wF:p9). At most 3 rounds, 60 minutes from 2026-12-26T22:09:55Z.
- Base commit: c242762. Snapshot, round 1: /tmp/bsc-review/corner-crashes-r1 (staged.diff, tree/).
- Tree: c167c65f20b97a992421aea4e01bfb493e5306c1

## What it is meant to do

The crash map found a corner's crashes by its place rounded to five decimals. For a few corners the listed count, the pop-up and "crashes recorded here" then differed: the ranking's place and the intersection's differ in the sixth decimal and can round apart (0 found), and a crash that is not the intersection's can lie at the same rounded place (one too many).

- `movement_map.html`: `siteBy` holds the intersection at each rounded place, a listed corner's own first. An intersection within 2e-6 degrees of a listed corner takes the corner's place. `crashesAt` and `crashesOn` count by intersection number, and by place only where there is no intersection.
- `WASAT`: the key an intersection had before, so a link already shared (`?corner=`) still opens it.
- `ranking.markers` gives each risky corner its intersection number (`si`), as the stand-out list has.

## Checks

- `make check`: 2,910 passed, 1 skipped; lint and types pass. New: `tests/test_corner_crashes.py` runs the page's own lines in node.
- The new lines run over the data of all 22 cities' biking and walking maps: every stand-out and risky corner's listed count equals the crashes found (4 stand-outs and a few risky corners differed before), and all 14,518 intersections' old link keys still lead to them.
- Looked at in Chrome, before and after, for one corner of each kind: at 390 px, print layout, and from a shared link. Pop-up, timeline, button and "recorded here" agree; no page error.

## Settled

- The other crash at the same place keeps its own dot; it is only not counted as the intersection's.

## Verdict, corner-crashes-1, round 1

- Tree: c167c65f20b97a992421aea4e01bfb493e5306c1
- CC-01 (confirmed, blocking) in movement_map.html:874–879. A ranked corner with si=7 and zero assigned crashes has no SITES entry because movement.py:655 only includes sites with hits. With SITES empty and a single si=null crash at the listed coordinates, crashesAt returns that crash. The pop-up offers a link and timeline for an unrelated crash. Retain the listed intersection ID even when it has no site entry. Reserve coordinate fallback for corners without an ID.
- CC-02 (confirmed, blocking) in movement_map.html:875–879, 927 and 959. Two listed sites at latitude 34.1 and longitudes -117.700002 and -117.7 share a five-decimal key. With RANKED in that order, IDs 6 and 7, and crash IDs by site [6,7,7], I got counts [2,2] instead of [1,2]. The last put wins. Pass the selected intersection ID through the pop-up, timeline, link and recorded-here count so each uses its own crashes. Keep the rounded key for legacy links with a deterministic fallback.
- I ran all five supplied Node cases through the test helpers and reproduced both findings with additional synthetic inputs. The reverse diff check passed. The available Python lacked pytest, so I ran the helpers directly. I did not rerun browser checks or the full suite.
- Verdict: changes required

## Round 2 request

- Snapshot: /tmp/bsc-review/corner-crashes-r2. Tree: a53e13782bf58f9934a8faf6809a8efcf7e2592a
- Both findings confirmed and fixed by one rule: before anything is looked up by place, each listed corner (RANKED, UNUSUAL, by `si`) is given a place, and so a key, of its own.
- CC-01: a listed corner with no entry in SITES is put in `siteBy` with its number, so only its own crashes count. By place only where there is no intersection.
- CC-02: a listed corner whose key an earlier one has moves 0.00001 degree (about a metre) east until its key is free, with its intersection, its circle and its kind of crash, so pop-up, timeline, link and "recorded here" each use its own number. The shared old key opens the first in the list.
- The same number at two far-apart places (made-up data in older tests, not real lists) leaves the second where it is.
- Tests added for both (`test_a_listed_corner_with_no_crash_has_none`, `test_two_listed_corners_at_one_rounded_place_each_have_their_own`, the second also with identical coordinates).
- Checks: `make check` 2,913 passed, 1 skipped. Run again over all 22 cities' two maps: no listed count differs, no old link lost. Looked at again in Chrome for the two real corners: pop-up, button, "recorded here", shared link, print; no page error.

## Verdict, corner-crashes-1, round 2

- Tree: a53e13782bf58f9934a8faf6809a8efcf7e2592a
- CC-01 and the original CC-02 cases pass. I ran all eight supplied Node cases through the test helpers, plus two additional synthetic cases. The reverse diff check passed. I did not rerun browser checks or the full suite.
- CC-03 (confirmed, blocking) in movement_map.html:877–885. The shift checks only earlier listed keys. Add an unlisted site 8 at (34.1, -117.69999) with one crash to the two-listed fixture with longitudes -117.700002 and -117.7. Site 7 shifts onto 8. The previously unambiguous link for 8 now returns [7,7] from crashesAt(read([34.1,-117.69999])). Reserve original site and model keys before choosing a spare key so the move cannot displace a neighbor.
- CC-04 (confirmed, blocking) in movement_map.html:878. Give both listed sites the exact coordinates (34.1, -117.7), with only site 6's estimate drawn (site 7 below the circle floor). The fallback here[0] moves 6's only circle to 7 even though its name matches 6. I got [7,7] for that circle instead of [6]. This assigns 6's estimate to 7 and leaves 6 with an empty outline. Match circles to their owners before shifting, reserving exact name matches and leaving a corner without a drawn estimate unfilled. Include the single-circle case in the regression tests.
- Verdict: changes required

## Round 3 request

- Snapshot: /tmp/bsc-review/corner-crashes-r3. Tree: 98817e151b79c26eef4d110a28e0ccb88f61a5b5
- CC-03, confirmed and fixed: the spare place is one that no intersection, listed corner, changed corner, drawn circle, dated change or crash has (`used`).
- CC-04, confirmed and fixed: a circle moves only with the corner it names; with none drawn for it, none moves. In all 42 maps drawn for the other cities, each of the 1,679 listed corners with a circle has exactly its name.
- Found while checking the other lists looked up by place: a dated change and a line's tag at the shared place stay with both corners, as before (`MOVED`). Two intersections with the same old key: the first keeps it.
- Tests added: `test_a_moved_corner_does_not_take_a_neighbours_place`, `test_a_circle_stays_with_the_corner_it_names` (either corner's circle drawn).
- Checks: `make check` 2,916 passed, 1 skipped. Over all 22 cities' two maps: no listed count differs, no old link lost, and no corner is moved (the rule is for later data). The two real corners looked at again in Chrome: the same as in round 2.

## Verdict, corner-crashes-1, round 3

- Tree: 98817e151b79c26eef4d110a28e0ccb88f61a5b5
- CC-01 through CC-04 resolved. All 11 synthetic Node cases passed through the snapshot's test helpers. The neighboring site's old link still returns site 8, the shift skips the changed corner, and the lone estimate stays with its named corner in both variants. Both shifted and original keys retain the dated event.
- No blocking findings remain. The reverse diff check passed. I relied on the handoff for the full suite, city-wide checks and browser results.
- Verdict: accepted
