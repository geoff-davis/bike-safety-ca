# Walking corners say when they are on the city line

- Status: accepted in round 2
- Next action: the user, to merge
- Base commit: `872ae98` (pull request 582's head with main merged in); snapshot: `/tmp/bsc-review/walk-line-1-r2/`
- Open findings: none
- Decisions needed from the user: the merge, after pull request 582's

## Loop

- Loop ID and round: `walk-line-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-walk-line`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-28T19:52:49Z`

## Handoff, round 1

- Tree: `fa84b0135db6a150edd97b006c175f47f459e4b4`
- Tier: Standard
- Intended behavior: a corner of the walking list that is on the city line has the same note as a biking one. The walking ranking and the walking map's cards already carry the mark (`on_city_line`, `l`), by the same 30 m rule. (1) `walking_corners.Corner.across` now reads `l`: `None` inside the city, a tuple of the cities across on the line, empty with none named. (2) The city page's walking list and the corner page's walking part show the tag, through `build.walking_line_note`; `line_note` and it share `_line_tag`, and the rank it gives in a neighbour is from that neighbour's walking list. (3) A deck's walking corners follow the biking rule: one inside the city first, and one on the line only where no other will do, with `deck.ON_LINE`, on the up-close slide, the pattern slide and the closing card.
- Changed areas: `site/walking_corners.py`, `site/build.py` (`_walking_list` takes the site), `site/corner_pages.py`, `site/deck.py`, `site/deck_both.py`, four test files.
- Verification: full `make check` passed (3319 passed, 1 skipped). Run on all 22 cities' maps: each listed walking corner on the line has its note, and no walking map's mark differs from its ranking's.
- Settled decisions (do not re-report): the stand-out list itself keeps its order; only what a deck picks from it changes. The words are the biking list's.
- Known limitations and out of scope: a neighbour is named only where the ranking file names it, as for biking. No corner is removed from any list. The snapshot's tree has pull request 582, reviewed in its own loop.

## Verdict, walk-line-1, round 1

- Tree: fa84b0135db6a150edd97b006c175f47f459e4b4
- WL-01 (confirmed, blocking) — `site/build.py:1963–1967`. The city page tags the walking table and folded rows, but the remaining ranked links under “Pages for … more intersections on this list” omit the tag. I built the 12-corner fixture from `test_walking_corners_past_the_fold_are_linked_together` with `line={10: ["Westfield"], 11: ["Westfield"]}`. Rank 10 and the individual page for rank 11 show “On the boundary with Westfield”. The city’s walking list shows rank 11 as a bare link, leaving its boundary status out. Include `walking_line_note(site, city, c)` after each link in `more` and cover that case alongside an interior corner.
- Verification: Reverse diff check passed. 125 focused tests passed, including the biking neighbor-rank regression, and one data-dependent test skipped. I used synthetic fixtures and did not verify the real city maps.
- Verdict: changes required

## Handoff, round 2

- Tree: `da2d494493cf2dce8c1cf65ed30853ca7cf01e2b`
- WL-01, confirmed and fixed: the links past the fold ("Pages for … more intersections on this list") have the note after each corner on the line.
- Test: `test_walking_corners_past_the_fold_are_linked_together` now has one of its two corners on the line and one inside.
- Verification: full `make check` passed on the staged files.

## Verdict, walk-line-1, round 2

- Tree: da2d494493cf2dce8c1cf65ed30853ca7cf01e2b
- WL-01 resolved. The additional walking links now use the same boundary note as the table rows. No new blocking findings.
- Verification: The reverse diff check and 54 focused tests passed. In a synthetic 13-corner build, ranks 10 and 11 both named Westfield, rank 12 showed the boundary without a named neighbor, and rank 13 had no tag. The links stayed in rank order. I did not inspect real city maps.
- Verdict: accepted
