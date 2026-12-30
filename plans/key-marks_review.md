# Review: key-marks

## Current state

- Status: complete, accepted in round 1
- Next action: pull request; merge only on the user's word
- Base commit: `9825cbfba71990ddb0c0e4be3873ed130cc4b9db`; snapshot: `/tmp/bsc-review/key-marks-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `key-marks-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-key-marks`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-30T18:21:38Z`

## Handoff, round 1

- Tree: `2e056ef38b48025c5fe7293a7c820573c856f41c`
- Tier: Standard
- Intended behavior and acceptance criteria: the user did not find what the "+N" dashed box and the
  broken lines mean. The crash map's key at diagram zoom now shows each mark as a picture with a few
  words, under "Marks on a diagram", in place of the gray sentence that listed them. Seven marks, six
  where the records have no fault. The pictures are written once (`G` in `legendBody`) and used here
  and in "How to read a diagram". They are hidden from screen readers; each mark's name ("dashed
  box: ") is there for them, out of sight. On paper the short marks are left out where the long list
  is printed, and printed where the long list does not fit the sheet (`tall()`). At most 40 px taller
  than before at 1280x800; reachable by scrolling on a phone, with nothing overflowing sideways.
- The key without directions (walking maps, drafts elsewhere) says what "+2 more" is; Finnish follows.
- Changed areas: `src/bike_safety_ca/report/movement_map.html` (styles, `legendBody`), `words/fi.json`,
  four tests' expected words, `docs/guide.md`, `site/how-to.md`, the demo map.
- Verification (implementer): `make lint`, `make typecheck` pass. Full run: 3549 passed, 1 failed on the
  old sentence in `test_other_place.py`, now changed to the new mark; the seven test files that cover
  the page pass. The full run is repeated before the commit.
- Seen in Chrome on San Francisco's Market / Octavia: key content 558 px before, 596 after at
  1280x800; 719 and 742 at 390x700 (sheet scrolls, no sideways overflow); at 768x1024 and 820x1180 the
  opened key fits whole. Also Los Altos from a link to one crash at both widths, a San Francisco walking
  map, and the print of Market / Octavia (short marks, as the long list does not fit there).
- Settled decisions (do not re-report): "cyclist facing traffic, from the directions only" is the
  filter's own wording; a wrong side the police recorded is drawn solid, so the dotted mark does not
  name it. The closed key's one line and its starting closed up to 1,000 px are unchanged.
- Known limitations and out of scope: no city map is remade here.

## Verdict, key-marks-1, round 1

- Tree: 2e056ef38b48025c5fe7293a7c820573c856f41c
- Findings: No correctness issues found. Checked the shared pictures, screen-reader labels, conditional fault mark, print fallback and English and Finnish wording for maps without directions.
- Verification: All 837 tests in the seven focused files passed in the snapshot. I relied on the handoff for browser measurements and did not rerun the full suite.
- Verdict: accepted
