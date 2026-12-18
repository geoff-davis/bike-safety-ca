# Review: deck-card

## Current state

- Status: complete (loop `deck-card-2` accepted round 1)
- Next action: push to PR #404
- Base commit: `b67f499514cce8399be1646360a065bb3fd2284d`; snapshot: `/tmp/bsc-review/deck-card-l2-r1/` (loop 2; base for it: `b38dea74a0e2c58ed976dc321342fd3c1e62d292`, PR #404 head)
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `deck-card-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-deck-card`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-16T20:07Z`

## Handoff, round 1

- Tree: `1f906db02c8ceb3dfe765a9510c55412c3497536`
- Tier: Standard
- Intended behavior (Geoff picked option B for city pages and placement 1 for the home page):
  1. A city's page offers its slide deck as a card (`deck_card`) right under the lead buttons ("Open the crash map", "Print the two-page briefing") and above the Reports box: a small picture of the deck's cover (the cover's stand-out map, else the city's crash-map picture, else an empty dark-green tile), "A short slide deck: <City> in <N> slides", a line on what it is for, and "View slides →". The whole card is one link to `deck/index.html`. The "A short slide deck to show city staff" line leaves "Preparing for a meeting" (the card is just above it).
  2. The home page offers the site's deck as the same card under the at-a-glance figures and fine print, in the right column on a desktop: "New here? See the site in <N> slides", "What it shows, with examples from its cities.", the picture being the first map on the site deck's cover (`<city>/deck/stand-out.webp`). The one-line "Showing the site to someone?" mention under "How to use this site" is removed.
  3. N is counted from the deck page the build just wrote (`deck_shape`: `<section class="slide` tags), and the cover picture is the first `<img>` inside the first slide only. No deck slides: no card.
  4. Styling (`style.css`): filled soft green, no border, so it doesn't read as another reports box; on a phone (≤640px) a smaller cover and no line under the title, so it stays short; hidden in print like the lead buttons.
- Changed areas: `src/bike_safety_ca/site/build.py` (`SLIDE`, `COVER_PICTURE`, `deck_shape`, `deck_card`, `city_page` params `slides`/`cover`, `home_page` params `slides`/`cover`, `build` wiring), `src/bike_safety_ca/site/style.css`, `tests/test_site.py` (new `test_a_deck_shape_is_its_slides_and_its_cover_picture`, `test_a_deck_card_links_the_deck_with_its_cover`, extended `test_the_city_page_links_its_deck_and_the_build_writes_it`, phone-hidden list in `test_a_narrow_screen_keeps_a_table_s_headings_and_scrolls_it_in_its_own_box` gains `a.deck-card .says`).
- Verification: `make check` | staged tree | 2018 passed | none | bsc-implementer-3. Real data (not shown to the reviewer): home page and every city page re-rendered with this code over the 2026-12-16 deck build; Palo Alto and the home page looked at at 1280 px and 390 px (card under the buttons / under the figures, cover shows the stand-out map, phone card about 100 px tall, the old home-page line gone so the city list moves down about 30 px).
- Settled decisions (do not re-report): placement (Geoff's picks); the meeting list drops its deck line; the card's image has empty alt because the card's text names it; the home page's card text.
- Known limitations: the slide count is read back from the deck's HTML rather than passed from `deck.py`, so `deck.py` (also changed by open PR #403) is untouched.

## Verdict, deck-card-1, round 1

- DCARD-01 (confirmed, nonblocking) in `src/bike_safety_ca/site/build.py:1569–1570`. In the synthetic Plainville build, the card promises “the corners that stand out” but its three slides are Cover, The crash map and Use it to. The deck has no stand-out corners. Consider a purpose-only description for decks without those figures. The link, count and fallback cover are correct.
- The staged diff matched the snapshot. All 173 deck and site tests passed. A synthetic build with placeholder images verified the home and city stand-out cover paths, crash-map fallback, one card per page and counts matching the linked decks. Chrome PDF output hid the card. I did not inspect real city data or independently check phone rendering.
- Verdict: accepted

## Handoff, round 2

- Tree: `ee548e3ebfd6dff2f2db9a3b3e76b27552b4d6e7`
- DCARD-01 fixed: the city card's line no longer lists slides ("To show city staff or a meeting, one picture at a time."), since a deck leaves out slides it has no figures for. `test_the_city_page_links_its_deck_and_the_build_writes_it` now checks Plainville's card does not mention stand-out corners.
- Verification: `make lint`, `make typecheck` pass; `tests/test_site.py tests/test_deck.py`: 173 passed. Full `make check` runs again before the commit.

## Verdict, deck-card-1, round 2

- DCARD-01 resolved. Plainville’s card no longer promises stand-out corners. Both synthetic city pages showed one card with the correct slide count with thumbnails enabled and disabled.
- DCARD-02 (confirmed, nonblocking wording issue) in `src/bike_safety_ca/site/build.py:1571`. With thumbnails disabled, Plainville’s three-slide deck has no pictures but the card still says “one picture at a time.” “One slide at a time” would also cover this build mode.
- The staged diff matched the snapshot. All 173 deck and site tests passed. I checked synthetic builds and did not repeat the print check this round.
- Verdict: accepted

## Handoff, round 3

- Tree: `db675ed8c7f36f20494660745410b522daf09b6e`
- DCARD-02 fixed: the card's line reads "To show city staff or a meeting, one slide at a time." (no promise of pictures).
- Verification: `make lint` passes; `tests/test_site.py tests/test_deck.py`: 173 passed. Full `make check` runs again before the commit.

## Verdict, deck-card-1, round 3

- DCARD-02 resolved. Both synthetic city cards say “one slide at a time” with thumbnails enabled and disabled. Each card still links to the correct deck and shows its slide count. No open findings.
- The staged diff matched the snapshot. All 173 focused tests passed and mypy found no issues in 144 source files. I checked generated HTML and did not repeat the print check.
- Verdict: accepted

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| DCARD-01 | wording | no | `city_page` deck card line | fixed | Plainville assertion in `test_the_city_page_links_its_deck_and_the_build_writes_it` |
| DCARD-02 | wording | no | `city_page` deck card line | fixed | "one slide at a time" |

## Loop deck-card-2

- Loop ID and round: `deck-card-2`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-deck-card`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Expires (UTC): `2026-12-16T20:28Z`

## Handoff, deck-card-2, round 1

- Tree: `25a8c0787464f89384fa5f7678e73944ec9eefe6`
- Tier: Light (wording only)
- Intended behavior (Geoff: the card's description "isn't quite what the deck contains ... the deck is more an overview of how the site's tools work, designed to introduce a prospective user to the site"): the cards describe the decks as a tour of the site's tools, not the city's findings.
  - City card: "A quick tour, in N slides"; "What this site's maps show for <City>, and how to use them. Good for introducing the site to someone."; "View slides →".
  - Home card: "New here? Take a quick tour in N slides"; "How the site's maps and tools work, with examples from its cities."
  - Nothing else changes; the decks themselves are untouched.
- Changed areas: `src/bike_safety_ca/site/build.py` (the two `deck_card` calls), `tests/test_site.py` (`test_the_city_page_links_its_deck_and_the_build_writes_it`), this file.
- Verification: `make check` | staged tree | 2018 passed | none | bsc-implementer-3.
- Settled decisions (do not re-report): everything accepted in loop `deck-card-1`; the wording is Geoff's direction.

## Verdict, deck-card-2, round 1

- No findings. In a synthetic build, the home card and both city cards matched the requested titles, descriptions and “View slides →” text. The city names were correct and each count matched the linked deck. The deck generator was unchanged.
- The staged diff matched the snapshot. All 173 deck and site tests passed. I checked generated HTML without thumbnails and did not repeat browser or print checks for this wording change.
- Verdict: accepted
