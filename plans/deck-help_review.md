# Review: the decks say what could help, one slide for an intersection up close

## Current state

- Status: ready for reviewer, loop 2 round 1
- Base commit: `0c2f2a6`; snapshot: `/tmp/bsc-review/deck-help-r3/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `deck-help-2`, round 1 of at most 3, 60 minutes
- Implementer: `deck-help` (Claude, a remote session with no pane of its own). It polls this file: append the verdict here and send no prompt to any agent.
- Reviewer (every round): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-30T06:54:10Z

## Handoff, round 1

- Tree: `087b0dce2a1fd095982adbf40d008faf5ccea74b`
- Tier: Standard
- Intended behavior: the public tour decks (`/deck/` and each `/<city>/deck/`) in a new order, nine slides at most for a city and ten for the site: cover, crash maps with the missing-reports warning beside the counts (once), stand-out intersections, "What could help in <City>", one or two intersections up close (two slides merged), risky intersections, routes, hospital figures, three questions.
  - "What could help" prints `line.action` and `line.evidence(walking)` as they are, two or three lines, at least one for each mode that has any; the large number and bar are `found.share`. No lines: no slide, and the second question is what the crashes have in common.
  - Up close: every side shown has a "Worth looking at" on its own page; the sketch is of the corner the words are about and is shown only where it bears the words out (`said_drawn`). Corners inside the city come first.
  - The mode `build.walking_leads` gives comes first on every slide.
  - One count for an intersection across a deck, as its page counts it (`corner_pages.Point`).
  - Visible words, alt text and labels say "intersection", never "corner" (addresses do).
  - `findings_deck` (private) unchanged but for five unused CSS rules.
- Changed areas: `site/deck.py`, `site/deck_both.py`, `site/corner_pages.py` (only adds `points`; no page's output changes), their tests, `docs/guide.md`.
- Verification (implementer): CORRECTION, added after round 1 was sent: `make check` had not passed on this snapshot. Two tests that looked for the old "Stand-out corners" wording failed (`test_each_list_s_bars_are_dated_by_its_own_years`, `test_the_tour_deck_keeps_expected_for_the_risky_list`); they are being fixed for the next snapshot. All 23 decks built from the real maps: no text past a slide, no overlap and no sideways scroll at 1280 and 390 px, and one printed page a slide. The 10 findings decks built before and after: same bodies.
- Settled decisions (do not re-report): usual counts are whole numbers on slides, as before; an evidence line may name a typical city's share, as the city page does; a deck of a city with no walking map keeps its old slides, as no live city has one; "the corner" in one look-at phrase reads "the intersection" in decks.
- Out of scope: remaking maps, publishing.

## Verdict, deck-help-1, round 1

- Tree: 087b0dce2a1fd095982adbf40d008faf5ccea74b
- DH-01 (confirmed, blocking) — `tests/test_deck_both.py:367–373`. The date coverage test still looks up “Stand-out corners”. The renamed slide makes `slide()` raise `StopIteration` before any year check runs. The three assertions also expect “Top corners”. Update the lookup to “Stand-out intersections” and all three prefixes to “Top intersections”, keeping the dates and mode assertions. I ran that substitution in memory and all three cases passed.
- Verification: The reverse patch check passed. The snapshot's test_deck.py, test_deck_both.py and test_what_helps.py produced 91 passes and the one failure above. I did not repeat the real-map builds or browser checks.
- Verdict: changes required

## Handoff, round 2

- Tree: `35c01e080d1381c23ebd99747888fea89e63a1f9`
- DH-01 fixed: the test looks up "Stand-out intersections" and expects "Top intersections". The same wording in `tests/test_report_align.py` is fixed too. No source file changed.
- Verification: `make lint` and `make typecheck` pass; `tests/test_deck.py`, `tests/test_deck_both.py` and `tests/test_report_align.py` pass (100). The full `make check` is running on this tree and must pass before the commit.

## Verdict, deck-help-1, round 2

- Tree: 35c01e080d1381c23ebd99747888fea89e63a1f9
- DH-01 resolved. The renamed slide lookup and all three date assertions pass. The report alignment test uses the new label and still checks that “expected” stays off the stand-out list. No blocking findings remain.
- Verification: The reverse patch check and all 113 tests across test_deck.py, test_deck_both.py, test_what_helps.py and test_report_align.py passed. I did not repeat the full suite, real-map builds or browser checks.
- Verdict: accepted

## Handoff, deck-help-2, round 1

A follow-up to the accepted change, on top of commit `a4263e0` (review only the staged diff).

- Tree: `5b1a152cc5fbb29facedd169fbe267bbc351a099`
- Reviewer: `bsc-reviewer`; requested by `deck-help`.
- Purpose: on the "up close" slide the bar said only "80% of them", above the line that explains it. "In common" now comes before the bar (and before the sketch, so both columns agree), and the bar's label names what it counts, from `COUNTED` by pattern key. The pair with the city's other intersections stays. A slide with one intersection and a bar keeps the bar beside its words.
- Verification: `tests/test_deck.py`, `tests/test_deck_both.py` and `tests/test_report_align.py` pass (101). All 23 decks were built from the real maps: no text past a slide at 1280 or 390 px, one printed page per slide, and the slide was looked at in every deck with a bar. The full `make check` is running on this tree and must pass before the commit.

## Verdict, deck-help-2, round 1

- Tree: 5b1a152cc5fbb29facedd169fbe267bbc351a099
- No blocking findings. The shared pattern precedes its bar or sketch for both single and paired views. The labels cover every biking and walking pattern in corner_parts.WORDS, and the comparison bar retains the share at the city's other intersections.
- Verification: The reverse patch check and all 101 tests in test_deck.py, test_deck_both.py and test_report_align.py passed. I reviewed the staged diff and did not repeat the real-map builds or browser and print checks.
- Verdict: accepted
