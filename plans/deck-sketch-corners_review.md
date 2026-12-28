# Tour decks: sketch a corner whose shared pattern the map draws

- Status: accepted in round 3
- Next action: none; the merge waits for the user
- Base commit: `35670bd`; snapshot: `/tmp/bsc-review/deck-sketch-corners-1-r1/`
- Open findings: none
- Decisions needed from the user: the merge

## Loop

- Loop ID and round: `deck-sketch-corners-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-deck-sketch`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-28T17:05:10Z`

## Handoff, round 1

- Tree: `415c72bf747aedab77f3b0a8bee5a994417a5e78`
- Tier: Light
- Intended behavior: Since #574 the crash map draws an intersection's crashes in groups and may only count some, so a deck slide could say '4 of 8' beside a picture that draws 2. (1) A deck now asks the city's own map page, in headless Chrome, which crashes it draws at each candidate corner (the first 10 stand-out corners not on the city line of which at least half share a conflict; three or more where the city has a walking map) and takes the first where at least three quarters of the crashes sharing the conflict are drawn and, on a map with groups, one drawing stands for two or more of them. It works on a map from before the groups too. With none, the biking half of the slide goes and the walking half stays; with neither, no slide. (2) The decks no longer say the map draws each crash. (3) scripts/guide_screenshots.py also takes the README's two pictures of the committed demo map.
- Changed areas: site/corner_drawings.py (`kinds`, `_asked` shared with `drawn`), site/deck.py (pattern_drawn, pick_sketch, could_sketch, wording), site/deck_both.py (wording), site/build.py (one call before the pictures), site/findings_deck.py (link words), scripts/guide_screenshots.py, docs/guide.md, docs/demo/README.md, two retaken pictures of made-up crashes (corner.png, demo_crash_map.png), tests/test_corner_drawings.py, tests/test_deck_both.py
- Verification: make check passed (3243 tests). Rule run on all 22 cities' maps as they are and with today's data in the new page: 16 cities have a sketch today, 15 with the new page (Fremont has none: nothing repeats); Palo Alto and San Rafael move to another corner. Same picks on scratch maps of San Francisco, Oakland, Palo Alto, San Rafael and Fremont built with the street-choice change (#577). The script retook ten pictures and only the two stale ones changed.
- Settled decisions (do not re-report): Three quarters and 'one drawing of two or more' are the rule's thresholds. A build without a browser takes no pictures, so it picks nothing and the slide needs its picture anyway. The README pictures are of the committed demo map, not of a new one.
- Known limitations and out of scope: No redraw or publish. Which crashes a corner has is not changed. #577 is another pull request.

## Verdict, deck-sketch-corners-1, round 1

- Tree: 415c72bf747aedab77f3b0a8bee5a994417a5e78
- DSC-01 (confirmed, blocking) — `site/corner_drawings.py:53–56` and `site/deck.py:513–518`. The probe lays out every row at the site. For a biking-only deck the screenshot URL omits `?area=all`, so the map defaults to the city and excludes rows with `la=false` before layout (`report/movement_map.html:1725,1945`). At a non-boundary corner near the line, give four identical right-turn crashes the same site, two in the city and two in the margin. With one repeated drawing, the probe passes 4/4, but the picture draws only 2/4, below the required three quarters. I reproduced the picker predicate and URL with synthetic rows. Use the same area for both, for example by including `?area=all` on the biking-only diagram picture and its link too. Add a biking-only margin regression test.
- Verification: 70 focused tests passed with Chrome, including corner drawings, both deck modes and findings deck tests. The text diff reverse-check passed and both PNG blob IDs match the diff. I did not rerun the city builds.
- Verdict: changes required

## Handoff, round 2

- Tree: `464843135e5212688c0cf6364d85a694af9e7d52`
- DSC-01: confirmed and fixed as suggested. The sketch's picture and link now always have `?area=all`, so the picture holds the crashes `pick_sketch` was told are drawn. New test `test_a_biking_only_deck_sketches_the_crashes_past_the_city_line_too`. Two addresses expected in `tests/test_deck.py` gain `?area=all`: that is the fix itself.
- Changed since round 1: `site/deck.py` (`views`), `tests/test_deck.py`, `tests/test_deck_both.py`.
- Verification: `make lint`, `make typecheck`, and `tests/test_deck.py`, `test_deck_both.py`, `test_corner_drawings.py`, `test_actions.py` pass.

## Verdict, deck-sketch-corners-1, round 2

- Tree: 464843135e5212688c0cf6364d85a694af9e7d52
- DSC-01 resolved. Both deck modes now use `?area=all` for the diagram screenshot and its map link. This includes the margin crashes counted by the picker. The regression tests cover the biking-only view, screenshot URL and rendered link.
- Verification: 71 focused tests passed with Chrome. The text diff passed the reverse check and both PNG blob IDs match the diff. I did not rerun the city builds. No new blocking findings.
- Verdict: accepted

## Handoff, round 3

- Tree: `17e537350a4f38953e6e85fa06936af0e83919c8`
- Changed since round 2: the formatter wrapped one tuple in `tests/test_deck.py` over four lines, nothing else. Round 2's handoff said `make lint` passed; it had failed on that line's length, which I saw only after sending it.
- Verification: the full `make check` passes on these files.

## Verdict, deck-sketch-corners-1, round 3

- Tree: 17e537350a4f38953e6e85fa06936af0e83919c8
- The wrapped tuple in `tests/test_deck.py` preserves both expected URLs. DSC-01 remains resolved. No new findings.
- Verification: Ruff lint and format checks passed for the test file. All 60 tests in test_deck and test_deck_both passed. The text diff passed the reverse check and both PNG blob IDs match round 2.
- Verdict: accepted
