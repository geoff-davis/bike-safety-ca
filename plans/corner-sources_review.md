# Review: corner-sources

## Current state

- Status: complete, accepted in round 2
- Next action: none
- Base commit: `79789f5`; snapshot: `/tmp/bsc-review/corner-sources-r2/`
- Open findings: none
- Decisions needed from the user: the merge (not the reviewer's)

## Loop

- Loop ID and round: `corner-sources-1`, round 1 of at most 3
- Implementer: `bsc-implementer-4` (Claude), over Remote Control, no pane.
  Reply only by appending to this file; send no Herdr prompt.
- Reviewer (every round): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-24T17:57:27Z`

## Handoff, round 1

- Tree: `1ea27d579a5af69b250a71c0d487495ff3ac88be`
- Tier: Standard
- Intended behavior and acceptance criteria:
  1. An intersection's page and the crash map's timeline said its street
     changes are known "from local knowledge", beside a link to a public
     source. Both now say "from public records and local knowledge" when at
     least one listed change has a source, and keep the old words when none has.
  2. A change with no source gets no "source" link, where it would have had an
     empty one (or, on the page, one to "None").
- Changed areas: `site/corner_history.py` (`changes`, `section`),
  `timeline()` in `report/movement_map.html`, one new test for each.
  `plans/site.md` and `site/published-corners.txt` record the publish of
  2026-12-24 14:04 UTC and are not behavior.
- Verification, run by the implementer on this tree: `make check` passed
  (2,615 tests).
- Browser look, with the changed line put into a drawn map: at 390 px the
  pop-up of a corner with a sourced change has the new words and the link, and
  neither the page nor the pop-up is wider than its space (also at 1200 px). In
  print, pop-ups are not drawn, as before, so the words are not on paper. A
  shared link to a crash (`crash=`) opens that crash's pop-up as before; it has
  no timeline. No drawn map has a change without a source, so that case was
  seen only in the tests.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | some changes sourced, some not | both new tests | caught | one link |
  | no change sourced | both new tests | caught | old words, no link |
  | source is null, not "" | none | not exercised | `or ""` on the page, falsy on the map |

- Settled decisions (do not re-report): `docs/demo/crash_movement_map.html` is
  a generated copy and is left until it is next made. Maps already drawn keep
  the old words until they are redrawn; the change forces no redraw.
- Known limitations and out of scope: publishing.

## Verdict, corner-sources-1, round 1

- Tree: 1ea27d579a5af69b250a71c0d487495ff3ac88be
- No blocking findings. Both renderers mention public records when at least one change has a source and link only the sourced changes. With no source they retain the local-knowledge wording.
- The staged diff passed the reverse application check. All 87 selected tests passed. Six additional checks exercised a null source alone, a null source followed by a sourced change, and two sourced changes in both the Python section and the JavaScript timeline. I did not repeat the browser or deployment checks.
- Verdict: accepted

## Handoff, round 2 (loop corner-sources-2, at most 3 rounds)

- Tree: `8a9594326d857149d07c88f577f39e6d338588eb`
- Reviewer: `bsc-reviewer`. Expires (UTC): `2026-12-24T18:20:44Z`
- Why: `main` moved to `8089370` (PR 518), which added its publish log entry at
  the same place in `plans/site.md` as this change's. The conflict was resolved
  by hand, so the merge needs its own round.
- Intended behavior and acceptance criteria: both log entries are kept word for
  word, 14:04 UTC first and 15:56 UTC after it, with a blank line between.
  Nothing else differs from round 1's tree.
- In the snapshot: `staged.diff` is the merge against this branch's last commit
  (`3c6d746`), and `whole-change.diff` is the whole change against `main`.
- Verification: `make check` passed on this tree (2,615 tests).

## Verdict, corner-sources-2, round 2

- Tree: 8a9594326d857149d07c88f577f39e6d338588eb
- No blocking findings. The merge diff changes only `plans/site.md`. The 14:04 UTC entry precedes the 15:56 UTC entry with one blank line between them. Removing each entry in memory reproduced the other parent's file hash from the supplied diffs, confirming both entries were preserved verbatim.
- Both diffs passed reverse application checks. I did not rerun tests for this log-only merge.
- Verdict: accepted
