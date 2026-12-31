# Review: how-to-pictures-safer-corners

## Current state

- Status: complete, accepted in round 1
- Next action: none
- Base commit: `586a3daac1f073eb992c659d126e5d66e74ff927`; snapshot: `/tmp/bsc-review/how-to-pictures-safer-corners-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `how-to-pictures-safer-corners-1`, round 1 of at most 3
- Implementer: `bsc-how-to-pictures` (Claude, a remote session with no pane). Reply by
  appending the round and its verdict to this file only; send no prompt to any pane.
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-31T18:49:40Z

## Handoff, round 1

- Tree: `89a19b41319fa7e5b0fb90243b83035cb9165ca3`
- Tier: Small
- Intended behavior and acceptance criteria: the 10 pictures of the how-to guide show the
  Safer Corners mark, and the name where a page's bar gives it, in place of the old shield
  and name. They still match the words and alt text in `site/how-to.md`, which are unchanged.
- Changed areas: `site/images/how-to/*.png` only. No code, no text.
- How they were made: eight with `scripts/guide_screenshots.py` as it is, from the made-up
  demo city. The two route map pictures are of Berkeley's published draft study, as before
  (#72), with the script's own `route_pictures` on a throwaway build of Berkeley alone.
- Differences besides the mark and name, both in the route map pictures: the bar has the
  Share button that the site's route pages have, so the page sits 14 px lower.
  `route-danger.png` was saved with `quantize(256, kmeans=3)`: the script's plain
  `quantize(256)` turned its green trip lines blue-grey.
- Verification: `make lint`, `make typecheck` and `make test` on the staged files: clean,
  3801 passed, 1 skipped. Each picture was looked at and compared with the old one by
  pixel, and the guide's page was looked at 900 px wide with the new pictures in it. The
  corner and figures the script prints are those the guide quotes.
- Settled decisions (do not re-report): the pictures alone change here.
- Known limitations and out of scope: since #649, `--routes` needs the build's `ca` folder
  (`--routes BUILD/ca`), because `ROUTE_PAGE` has no `ca/`. The script is left for a change
  of its own. The route map guide's pictures are walkbike-routes'.

## Verdict, how-to-pictures-safer-corners-1, round 1

- Reviewer: bsc-reviewer
- Tree: 89a19b41319fa7e5b0fb90243b83035cb9165ca3
- No findings. I inspected all ten PNGs against the guide and alt text. All show the new mark, and both city page headers show Safer Corners. The demo counts, ranks and diagram match the guide. Both route images show the intended panel states, with the priority places visible and trip lines green.
- Verified the snapshot tree and checked the binary patch against the files. Only the ten pictures changed. I did not rerun the site build or test suite.
- Verdict: accepted
