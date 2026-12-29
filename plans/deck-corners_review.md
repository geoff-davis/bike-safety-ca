# Tour decks: corners inside the city first, and a sketch that can be read

- Status: accepted in round 2
- Next action: the user, to merge
- Base commit: `c439749`; snapshot: `/tmp/bsc-review/deck-corners-1-r2/`
- Open findings: none
- Decisions needed from the user: the merge

## Loop

- Loop ID and round: `deck-corners-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-deck-corners`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-28T19:13:46Z`

## Handoff, round 1

- Tree: `e36b90016bafddcc77b2bc75b3ad635326eaee01`
- Tier: Standard
- Intended behavior: (1) The crash map marks a corner on the city line with `l`, the cities across it, an empty list where none is named. The deck read its truth value, so no such corner was known. It now reads whether `l` is there. (2) Biking corners inside the city come first in a deck (the sketch, the close-up, the corner page); one on the line is shown only where no other will do, with the note `ON_LINE`. A line corner another city's deck has sketched comes last. (3) Of the corners whose pattern is drawn (`pattern_drawn`, unchanged), one with at most three drawings (`CLEAR`) and not of falls comes before the others. (4) The slide says how many of the crashes sharing the pattern were fatal and serious, and has a short key to the marks its picture has. (5) The picture is taken in a window half as wide at scale 2. (6) "about under 1" is now "under 1".
- Changed areas: `site/deck.py`, `site/deck_both.py`, `site/build.py` (`thumbnail` and `small_map` take `scale`; one set passed to `pick_sketch`), `site/corner_drawings.py` (`kinds` gives `all`), four test files.
- Verification: `make check` passed on the staged files. The rule was run on all 22 cities' new maps; the slide was looked at at 1280 x 800 and 412 px: no overflow, no overlap.
- Settled decisions (do not re-report): the thresholds; the first city in the build's order keeps a line corner two decks would share, and the second takes it only with no other. Pictures are retaken after the next redraw.
- Known limitations and out of scope: walking corners carry no city-line mark in the deck's data, so the walking half does not look for one. The map's own drawing of a right turn, which ends before the bend, is not changed.

## Verdict, deck-corners-1, round 1

- Tree: e36b90016bafddcc77b2bc75b3ad635326eaee01
- DC-01 (confirmed, blocking) — `site/deck.py:996–1019` and `site/deck_both.py:368–390`. The new city-line fallback reaches the closing question cards without ON_LINE. Using test_deck._site and a map with only the ELM fixture in UNUSUAL.c, facts selects Elm for both close and alike. With thumbnails disabled, slides(..., []) names Elm on both cards and never shows the city-line note anywhere. Even with pictures, the site deck can reuse a card without the corresponding example slide. Include the note on cards that name a boundary biking corner in both modes, or omit those boundary examples from the cards. Cover the no-thumbnail case and check the reused card.
- Verification: The reverse diff check and all 258 tests in test_deck, test_deck_both, test_corner_drawings and test_site passed. I reproduced DC-01 with synthetic inputs. I did not inspect real city maps.
- Verdict: changes required

## Handoff, round 2

- Tree: `d8edab4362d4a99c3aa12c2b0b3b417cea613afe`
- DC-01, confirmed and fixed: `deck.line_said(boundary)` adds the city-line note to the words of the first two closing cards, in `deck.py` and `deck_both.py`. The site's deck copies the card, so the note goes with it.
- New test: `test_a_closing_card_naming_a_corner_on_the_line_says_so`, both kinds of deck, a line corner and an inside one, with no pictures for the city's deck, and the site deck's reused cards.
- Verification: full `make check` passed on the staged files (3277 passed, 1 skipped). The closing slides of the two cities whose decks name a line corner were looked at at 1280 x 800 and 412 px: nothing runs over.

## Verdict, deck-corners-1, round 2

- Tree: d8edab4362d4a99c3aa12c2b0b3b417cea613afe
- DC-01 resolved. Both deck modes include the city-line note in each closing card that names a boundary biking corner. The note stays with the card when the site deck reuses it. No new blocking findings.
- Verification: The reverse diff check and all 262 tests in test_deck, test_deck_both, test_corner_drawings and test_site passed. I also rechecked the Elm fixture with and without thumbnails. Both cards include the note for named and unnamed neighbors and omit it for an interior corner. I did not inspect real city maps.
- Verdict: accepted
