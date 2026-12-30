# Review handoff: deck-first

- Status: ready for reviewer, round 2
- Loop ID and round: `deck-first-1`, round 2 of at most 3, 60 minutes
- Implementer: `deck-first` (Claude). Reviewer: `bsc-reviewer`; append the verdict to this file only and prompt no agent.
- Base commit: `83a21b6ce50cb730fbf755138f4c6a2e0541f481`
- Snapshot: `/tmp/bsc-review/deck-first-r2` (`staged.diff`, `tree/`)
- Tree: `71e9f55aa3c3f1e7227c6922d4fe78c4ed18699e`

## What it is meant to do

The last slide of a deck answers "Which intersections first?". It could name an
intersection that the deck's own stand-out slide does not show: the card took the first
one inside the city from the whole list, while the slide shows the first three. Now the
card takes the first inside the city of those shown, or else the first shown, with the
city-line note (`deck.first_shown`). This holds for walking, for biking and for the
biking-only deck. The site's deck takes this card from the city whose stand-out slide it
shows, not from a fixed list of cities.

## Settled

- The "up close" slide still picks its own intersection (`found.close`, `_closes`).
- The site's other two answers still come from their example cities (`ANSWERS`).

## Checks run

- `tests/test_deck.py`, `tests/test_deck_both.py` and `tests/test_report_align.py` pass (114).
  Two older tests set `close` with no `corners`, which the card now reads, so they set both.
- All 23 decks were built from the real maps and compared with the live ones: only one
  city's last slide and the site deck's last slide changed, and every card's intersection is
  on its stand-out slide. Those two were looked at wide, on a phone and in print.
- The full `make check` is running on this tree and must pass before the commit.

## Verdict, deck-first-1, round 1

- Tree: 71e9f55aa3c3f1e7227c6922d4fe78c4ed18699e
- DF-01 (confirmed, blocking) — `site/deck.py:1006,1106,1759`. The biking-only deck requires both `found.stand_out` and `found.corners` to show the bars, but the first answer only requires corners. With `test_deck._site(tmp_path)` and `deck.facts(site, city, MAP)`, the map supplies three corners and the ranking is absent. The city deck with no pictures has question 1 but no stand-out slide. The site deck does too when that city's up-close picture is available, because it falls back to the up-close city. Use the same displayed rows for the bars and the answer. If the map rows suffice, render the bars even without the separate ranking count. Otherwise omit the first answer when no bars are shown. Cover the missing-ranking case in both decks.
- Verification: The reverse patch check and all 114 tests in test_deck.py, test_deck_both.py and test_report_align.py passed. The separate synthetic probe reproduced DF-01 in both decks. I did not rebuild real decks or repeat the browser checks.
- Verdict: changes required

## Handoff, round 2

- Tree: `c1883d7214b3f4cc8cf86f02ccffc04f7e525e12`
- DF-01 fixed: the biking-only deck shows the bars whenever the map gives the corners, so the answer always has its slide. `Facts.stand_out` had no other use and is gone. The missing-ranking case is tested in both decks.
- Verification: `make lint` and `make typecheck` pass, and the three deck test files pass (115). The 23 real decks came out the same as in round 1. The full `make check` is running again and must pass on this tree before the commit.

## Verdict, deck-first-1, round 2

- Tree: c1883d7214b3f4cc8cf86f02ccffc04f7e525e12
- DF-01 resolved. In the missing-ranking case both decks now show the map's stand-out bars and name a displayed intersection in question 1. With no map rows, both decks omit the bars and that question. No blocking findings remain.
- Verification: The reverse patch check, all 115 tests in test_deck.py, test_deck_both.py and test_report_align.py, and four independent synthetic checks passed. I did not repeat the real-map builds or browser checks.
- Verdict: accepted
