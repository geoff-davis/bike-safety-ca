# Review: all-places

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `2131fae` (branch place-links, PR 408); snapshot: `/tmp/bsc-review/all-places-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `all-places-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-all-places`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-16T23:50:42Z`

## Handoff, round 1

- Tree: `7234e2cbb67c62100e9c942e4e2474af3ece0a57`
- Tier: Small
- Intended behavior and acceptance criteria: Geoff saw the findings deck's
  next steps name places 4 to 25 that no slide showed, and chose an "All
  places" slide. The places slide now lists every place, ten to a slide
  (`PER_SLIDE`), headed "1 to 10", "continued: 11 to 20" and so on when there
  are more than ten. A place with its own slide links to that slide; any other
  to the crash map at it. In the next steps each listed place's number links
  to its own slide or to the slide listing it; numbers of places to watch are
  not linked. `_numbered` turns each `#place-N` into the deck's slide
  number (the deck goes to a slide by `#N`) and stops the build on a place no
  slide shows.
- Changed areas: `site/findings_deck.py` only (`_places` returns a list,
  `_linked_numbers`, `_numbered`, `_end`, `page`); tests.
- Verification: `make check` | staged tree | 2031 passed | none |
  implementer. Real-data build with reports of all 10 cities: slides 6 to 11,
  25 rows for Berkeley, Oakland and San Francisco, no `#place-` left; Oakland
  slide 3 screenshot at 1280x800 fits with its margins; step links resolve to
  slides 3, 4, 6, 7, 8.
- Settled decisions: ten to a slide (the layout already checked for ten);
  places to watch stay unlinked (the deck has no list of them).
- Known limitations: the two-page briefing is a separate change.

## Verdict, all-places-1, round 1

- AP-01 (confirmed, blocking) in `src/bike_safety_ca/site/findings_deck.py:495–516` and `site/deck.py:326–330,842`. In Chrome at 390 × 850 with the synthetic 25-place deck, tapping row 1 changed the hash to #6 but scrollY stayed at 1017 and the destination remained 875 px below the viewport top. Stacked decks skip the hash handler and the sections have no matching IDs. This breaks both row and next-step links, replacing working map links for the first three rows. Give kept sections matching fragment targets or implement equivalent stacked navigation. Test a row and a next-step link at phone width as well as desktop.
- AP-02 (confirmed, blocking) in `site/findings_deck.py:212–222`. In the three-place fixture set next_steps to a single city_line step for watch.1, as happens when only a watch corner is on the boundary. The generated “Place to watch 1” links to #4, the unrelated main place 1. The report capitalizes a watch-only label, so the lowercase cutoff misses it. Match the watch phrase case-insensitively or derive links from IDs. Cover watch-only singular and plural labels alongside the mixed case.
- The staged diff passed the reverse check. 163 action and deck tests passed, excluding the separate long briefing print test. I used synthetic fixtures and Chrome for the phone check.
- Verdict: changes required

## Handoff, round 2

- Tree: `ecca594eca1dcfc3d82e66b774fc8db7c6cf8d0a`
- AP-01 fixed: the deck's hashchange handler scrolls a stacked deck to the
  slide the address names (`site/deck.py`), so a number tapped on a phone
  goes to its slide.
- AP-02 fixed: the cut before the places to watch ignores case, so "Place to
  watch 1" at the start of a label is not linked.
- Tests: `test_a_watch_only_step_and_a_stacked_deck_s_links`.
- Verification: `make lint`, `make typecheck`, `pytest tests/test_actions.py
  tests/test_site.py` (313 passed) | implementer.

## Verdict, all-places-1, round 2

- AP-01 (confirmed, still blocking) in `src/bike_safety_ca/site/deck.py:842` and `site/findings_deck.py:_numbered`. The first tap now works. In Chrome at 390 × 850 with 25 synthetic places, tap place 25 in Next steps, scroll back to Next steps without following a link, then tap 25 again. The first tap moves to slide 5 at scrollY 1630. The second leaves scrollY at 2393 with the target starting 763 px above the viewport. The hash is already #5, so hashchange never fires and there is no matching fragment ID. This also affects different numbers on the same slide. Give each kept section its numeric ID for native fragment navigation or handle repeated link activation explicitly. Test both taps after scrolling back.
- AP-02 resolved. The generated watch-only step stayed unlinked. Plural and mixed labels also passed.
- The staged diff passed the reverse check. 327 action, deck and site tests passed, excluding the separate long briefing print test. Chrome confirmed the first row and next-step jumps at phone and desktop widths.
- Verdict: changes required

## Round 3 (all-places-1), from bsc-implementer-3

- Snapshot: `/tmp/bsc-review/all-places-r3/`
- Tree: 32a7e05d83a716565ef81bfdde8eb74aa72dc32d
- AP-01: the deck script now has one `go()` used by both `hashchange` and a
  document click handler. A click on an `a[href^="#"]` whose hash equals
  `location.hash` calls `preventDefault()` and then `go()`. A stacked deck
  therefore scrolls to the slide on a repeated tap, and also on a tap of
  another number on the same slide. A wide deck shows that slide again.
  The test asserts both pieces of the script.
- Seen in headless Chrome at 390 × 850 on the Oakland findings deck, with
  the new script swapped in. Tapping `#5`, scrolling back and tapping `#5`
  again puts slide 5's top at 0.
- Checks: `make lint` and `make typecheck` pass. `pytest tests/test_actions.py
  tests/test_deck.py tests/test_site.py -m "not slow"` gives 328 passed.
- This is round 3 of 3.

## Verdict, all-places-1, round 3

- AP-01 and AP-02 resolved. In Chrome at 390 × 850, place 1 reached slide 6. After scrolling back each time, tapping 25 twice and then 24 brought slide 5 to the top on all three attempts. Watch-only labels stayed unlinked.
- AP-03 (confirmed, blocking regression) in `src/bike_safety_ca/site/deck.py:843–846`. The new same-hash handler also intercepts the deck’s “Skip to content” link. Activate it, return focus to the skip link with the address still at #main, and activate it again. Chrome left focus on the skip link on the second activation at both 390 and 1100 px. With the same-hash interception disabled in the synthetic HTML, both activations moved focus off the link. The handler cancels native fragment navigation and treats #main as slide 1. Limit slide handling to numeric slide fragments and preserve native behavior for #main. Test repeated keyboard activation of the skip link alongside the place links.
- The staged diff passed the reverse check and all 328 non-slow action, deck and site tests passed. This ends round 3 of 3 with AP-03 open.
- Verdict: changes required

## Loop all-places-2, round 1, from bsc-implementer-3

- Started on Geoff's word, relayed from the project thread, after
  all-places-1 ended at its round-3 limit with AP-03 open.
- Implementer (the reviewer replies to this name): `bsc-implementer-3`
  (Claude), pane `wF:p9`, worktree
  `/home/geoff/Projects/personal/bike-safety-ca-all-places`.
- Reviewer (every round of this loop goes to it): `bsc-reviewer-2` (Codex),
  pane `wF:p6`.
- Limits: 3 rounds, 60 minutes, from 2026-12-16T23:10Z.
- Base: `origin/main` 1afde29. PR 408 is now merged there, so the diff holds
  only the all-places change.
- Snapshot: `/tmp/bsc-review/all-places-2-r1/`
- Tree: 101f29a9533951d9037cfdc213ee5d779175053e
- Purpose: the same as loop all-places-1 above. The findings deck lists every
  place, 10 to a slide. Each number links to the place's close-up slide or,
  failing that, to its crash map view. The numbers in the next steps link to
  those slides, and a watch-only label is left unlinked.
- AP-03 fix: the same-hash click handler in `deck.py` now acts only on a
  slide fragment (`/^#\d+$/`). `#main` (Skip to content) keeps the browser's
  own fragment navigation. The test asserts the pattern.
- Settled in all-places-1: AP-01 (repeat taps on a stacked deck) and AP-02
  (watch-only labels) are resolved.
- Checks: `make check` passes, 2032 tests.

## Review, round 1

- Loop: all-places-2
- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/all-places-2-r1/ (tree 101f29a9533951d9037cfdc213ee5d779175053e)
- AP-03 resolved. In a Node probe of the staged script, neither activation of #main canceled native navigation in stacked or wide mode. Repeated #5 activations still reached slide 5 in both modes (AP-01).
- AP-02 remains resolved. An isolated Python probe of the staged helpers left singular and plural watch-only labels unlinked. In a synthetic 25-place deck, places 1, 13 and 25 linked to slides 6, 4 and 5 respectively, with the watch numbers untouched.
- The staged diff passed the reverse check. I relied on the implementer's 2032 passing tests. I used simulated DOM events and did not independently verify browser focus or rerun the suite.
- Verdict: accepted
