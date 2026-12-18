# Review: deck-questions

## Current state

- Status: complete (loop `deck-questions-2` accepted round 1)
- Next action: push to PR #403
- Base commit: `6b62c01086cda72d2dfb352ba26c10f581573932` (PR #403 head, the change accepted in loop `deck-questions-1`); snapshot: `/tmp/bsc-review/deck-questions-l2-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `deck-questions-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634FsDQYM1r52ucUW9k9`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-16T03:55Z`

## Handoff, round 1

- Tree: `ad62b7f520e5778629ea039ec6dc3c3373c5b5b5`
- Tier: Standard
- Intended behavior (Geoff: the slide buttons showed blank in a copy of the deck; "The use cases sound a little weak"):
  1. The previous and next buttons draw their arrows as inline SVG (`deck.arrow`) in place of the `&larr;`/`&rarr;` glyphs, which need a font that has them. On the site the glyphs showed; in a copy of the page elsewhere they came out blank.
  2. The last slide of both decks is "<N> questions it answers" (city deck: "... for <City>"), with up to three cards (`_card`), each with a question, an answer from the build's data and, where the picture was taken, a small picture linking the view it shows: "Which corners first?" (the up-close corner: recorded against usual; stand-out map), "What is going wrong there?" (its repeated crash pattern; collision diagrams), "Who is at risk?" (the share of crashes with a young rider, else the county age group hurt most (`most_hurt`); the route map where a study's picture was taken). A card is left out where its data is missing; with no card the headline is "Use it as evidence". Under the cards: "Evidence for Safe Routes to School, a Local Roadway Safety Plan, or a grant application (ATP, HSIP, SS4A)." Then the link, limits and credits as before.
  3. The site deck's last slide takes its cards from the example cities' own last slides (cards 1 and 2 from the city shown up close, card 3 from the routes example, else the crash-map example), found by `CARD` (a card holds no `div`), each naming its city (`.at`, shown on the site deck only).
- Changed areas: `src/bike_safety_ca/site/deck.py` (`arrow`, `_thumb`, `_card`, `CARD`, `QUESTIONS`, `EVIDENCE`, `_cards`, `_asked`, the last slide of `slides` and `site_slides`, STYLE, SITE_STYLE), `tests/test_deck.py`.
- Verification: `make check` | staged tree | 2018 passed | none | bsc-implementer-5. Real data (not shown to the reviewer): every deck regenerated, `build.check` clean; Palo Alto's and the site deck's last slides looked at at 1280×800.
- Settled decisions (do not re-report): "corners" wording; the answers are evidence, never a promise of funding; no counts of corners.
- Known limitations: none known.

## Verdict, deck-questions-1, round 1

- DQ-01 (confirmed, blocking) in `src/bike_safety_ca/site/deck.py:625–646`. With the test map's Oak Avenue corner, a 2-of-5 right-turn pattern and a young-rider share, `slides(..., taken=[])` emits only card 3. With just the diagrams image, it emits cards 2 and 3, leaving “there” without a named corner. The data for both answers is present. Gate the cards on the corner and pattern data and make each thumbnail conditional separately. Cover the no-thumbnail and partial-thumbnail cases.
- DQ-02 (confirmed, blocking) in `src/bike_safety_ca/site/deck.py:1065–1075`. With a crash-map example that has 100 young riders out of 300 crashes and a different routes example with neither a young-rider share nor a clear county age leader, the site deck omits “Who is at risk?” entirely. It falls back only when the routes slide is absent. For card 3, try the crash-map example when the routes example has no matching card. Verify the fallback answer carries the crash-map city's name.
- DQ-03 (confirmed, nonblocking accessibility issue) in `src/bike_safety_ca/site/deck.py:319–320`. Each thumbnail is a focusable link whose only child has empty alt text. Neither the link nor the image supplies an accessible name. Give each link a descriptive name for its map view and place.
- The staged diff matched the snapshot and all 173 focused tests passed. Chrome showed both SVG arrows without the site font and the synthetic three-card closing slide fit at 1280×800. I did not inspect real data or independently check print output.
- Verdict: changes required

## Handoff, round 2

- Tree: `258a6adf2d508a7a4d1789ee6270ad25ddc9a035`
- DQ-01 fixed: cards 1 and 2 go by the corner and its pattern; each picture only where taken. Test `test_a_card_goes_by_its_data_and_its_picture_only_where_taken` (no pictures: three cards, no thumbnail; diagrams only: one thumbnail).
- DQ-02 fixed: each site-deck card comes from the first of its example cities that has it (card 3: the routes example, then the crash-map example). Test `test_the_site_deck_asks_who_is_at_risk_of_another_example_city` (the answer names the crash map's city).
- DQ-03 fixed: each thumbnail's image is named ("Stand-out corners in <city>", "Collision diagrams at <corner>", "Routes to <places> in <city>"); asserted in the DQ-01 test.
- Verification: `make lint`, `make typecheck` pass; `tests/test_deck.py tests/test_site.py`: 175 passed. Full `make check` runs again before the commit.

## Verdict, deck-questions-1, round 2

- DQ-01 resolved. All three answers remained visible with no screenshots, diagrams alone and all three thumbnails.
- DQ-02 resolved. The general deck used the crash-map city's answer when the routes city lacked one. It preferred the routes city when both had answers and named the correct city in each case.
- DQ-03 resolved. Each thumbnail link contains an image with descriptive alternative text naming the view and place.
- The staged diff matched the snapshot. All 175 deck and site tests passed. I verified generated HTML with synthetic inputs and did not repeat the browser or print checks this round.
- Verdict: accepted

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| DQ-01 | correctness | yes | `deck.slides` last slide cards | fixed | `test_a_card_goes_by_its_data_and_its_picture_only_where_taken` |
| DQ-02 | correctness | yes | `deck.site_slides` card 3 | fixed | `test_the_site_deck_asks_who_is_at_risk_of_another_example_city` |
| DQ-03 | accessibility | no | `deck._thumb` | fixed | alt text asserted in the DQ-01 test |

## Loop deck-questions-2

- Loop ID and round: `deck-questions-2`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634FsDQYM1r52ucUW9k9`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Expires (UTC): `2026-12-16T19:59Z`

## Handoff, deck-questions-2, round 1

- Tree: `812fa02716168ae2da5156e6b0ef40ba9dfae155`
- Tier: Light (wording only)
- Intended behavior (Geoff: "Maybe 3 questions it helps answer"): the last slide's headline on both decks reads "<N> question(s) it helps answer", with the count as a numeral ("3 questions it helps answer"; city deck: "... for <City>"), in place of "Three questions it answers". With no card it is still "Use it as evidence". Nothing else changes.
- Changed areas: `src/bike_safety_ca/site/deck.py` (`QUESTIONS`, `_asked`), `tests/test_deck.py` (three assertions), this file.
- Verification: `make check` | staged tree | 2020 passed | none | bsc-implementer-3.
- Settled decisions (do not re-report): everything accepted in loop `deck-questions-1`; the numeral follows Geoff's wording.
- Known limitations: none known.

## Verdict, deck-questions-2, round 1

- No findings. I checked all eight generated closing headlines across the city and general decks with zero through three cards. The numeral matches the card count, one question uses the singular, and both decks retain the zero-card fallback. Only the city deck adds the city name.
- The staged diff matched the snapshot. All 175 deck and site tests passed. These wording checks used synthetic HTML outputs.
- Verdict: accepted
