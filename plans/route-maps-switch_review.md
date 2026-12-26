# Review: route-maps-switch

## Current state

- Status: complete, accepted in round 1
- Next action: none (the merge and the publish wait for the user's word)
- Base commit: `e468d6b481130784c9332c48943d6aa75076694a` (main); snapshot: `/tmp/bsc-review/route-maps-switch-r1/`
- Open findings: none
- Decisions needed from the user: none for the review; the merge and the publish wait for the user's word

## Loop

- Loop ID and round: `route-maps-switch-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-routes1226`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-26T17:52:17Z`

## Handoff, round 1

- Tree: `0715cdc97d99ec230f3f4ad60109ad29717d349c` (without this handoff file)
- Tier: Small
- Intended behavior: point the site at the 14 route map exports of 2026-12-26 (their mode buttons
  now read Biking, Walking, Driving and come first; the title names the mode; addresses start with
  the mode) and at the 11 route cities' folders of the same date; retake the guide's two route map
  pictures and name the buttons as they now read. No code changes.
- Why the 11 city folders change too: each city's `corner_states.json` records the route folders
  it was decided from, and the site build stops on a mismatch.
- Verification, all run by the implementer:
  - Route exports, old against new: same file names, every JSON and parquet file identical, no data
    line of the 232 changed pages differs (titles, labels and code do).
  - `site.redraw` maps and compare: 11 cities, 12,396 crashes; the 11 crash maps are byte-identical
    to the old ones, and only `corner_states.json` differs, in the route folder names alone.
  - The public site builds: the same 921 files, 580 of them pages, as the build that is live. What
    differs: the route pages, the guide's page and pictures, 56 PDFs made again (their words are the
    same but for the print date), the order of a few search entries, one line of
    `palo-alto/index.html` and a few thumbnails. No private report files; noindex kept.
  - Browser: the studies' main maps at 390 px with `#biking` and `#walking` open that mode with no
    sideways overflow.
  - `make check` on this tree: 2,879 passed.
- Settled decisions (do not re-report): `{mode}` links and the walking crash map are another pull
  request; the 11 cities without route maps keep their folders.
- Known limitations and out of scope: `output/` and the route exports are not in the snapshot, by
  rule.

## Review, round 1

- Tree: 0715cdc97d99ec230f3f4ad60109ad29717d349c
- No findings. Verified that only the dates changed in the 14 distinct route export paths and the corresponding 11 city folders. All point to 2026-12-26. The 11 cities without routes retain their previous folders.
- Both guide screenshots match the new button names and order. They show the same destination and trip limit before and after enabling the traffic danger layer. Both PNG blob IDs match the staged diff, and the text changes passed the reverse application check.
- I did not access external route exports or city outputs. The build, browser behavior and full test results rely on the implementer's verification. Merge and publication await the user's word.
- Verdict: accepted
