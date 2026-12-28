# Tour decks with walking beside biking

- Status: accepted, round 2
- Next action: the user, whether to merge
- Base commit: `6478c5a`; snapshot: `/tmp/bsc-review/walking-decks-1-r1/`
- Open findings: none
- Decisions needed from the user: the merge

## Loop

- Loop ID and round: `walking-decks-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-walking-decks`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-28T06:13:59Z`

## Handoff, round 1

- Tree: `8468fc41c9d473c44de446e03c286fe905f76a55`
- Tier: Standard
- Intended behavior: The slide deck of a city with a walking map (`<city>/deck/`) and the site's own (`deck/`) show walking beside biking, from the same data as the city, corner and map pages. A city short of something shows less: no walking ranking (a line says so, corner and questions biking only), fewer than three stand-out corners, no corner near the top of both lists (one page of each), no walking pattern the corner pages call well above the city's other intersections (that half is left out), no route study. A city without a walking map keeps its old deck.
- Changed areas: `site/deck_both.py` (new: the slides), `site/deck.py` (facts, pictures, the site's deck, style), `site/corner_pages.py` (the words of each side split out as `bike_words` / `walk_words`, used by the page and the deck; `read`), `site/build.py` (wiring, card text), `tests/test_deck_both.py`, `tests/test_site.py`, `docs/guide.md`.
- Verification: `make check` passes. Every one of the 22 city decks and the site's was drawn from the real maps and looked at in a browser at 1280 px and 412 px and printed: nothing cut off, overlapping or under 13 px on a phone; one page a slide.
- Settled decisions (do not re-report): Pedestrian and bike crashes are never added together. Whole numbers in bars and cards; the corner page's own words keep their decimals. A pattern needs three crashes in these decks (two are allowed in the old ones, unchanged). Hospital figures are of bike injuries only. Decks never name the printable reports. The corner's pop-up picture is no longer taken where the corner's page is shown. Route maps open in a mode by `#walking` / `#biking`.
- Known limitations and out of scope: The crash map page itself is not changed. The whole-site build with real data follows after the review. Merging and publishing wait for the user.

## Verdict, walking-decks-1, round 1

- Tree: 8468fc41c9d473c44de446e03c286fe905f76a55
- WD-01 (confirmed, blocking) — `src/bike_safety_ca/site/deck_both.py:294–324, 372–382`. A walking-only route export produces no paired shots from `route_views`. With the default route thumbnail available, the slide labels it “Biking routes to schools in Exampleton” and the last card claims “Walking and biking routes to 9 schools”. A bike-only export also gets the false two-mode card. Use neutral route wording for the fallback image and card, including its mode tag, unless the modes are known. Cover both single-mode cases through slide generation.
- WD-02 (confirmed, blocking) — `src/bike_safety_ca/site/deck_both.py:184–185`. With walking ranked over 2019–2023 and biking over 2015–2024, the shared caption dates both sets of bars 2015–2024. Each ranking supplies its own period. Use one caption when the periods agree and label the sides separately or omit the shared dates when they differ. Test the mismatched periods.
- Verification: Reverse diff check and 81 focused tests passed. Reproduced both issues with synthetic inputs based on test_deck_both. I did not inspect real maps or rebuild the live site.
- Verdict: changes required

## Handoff, round 2

- Tree: `eae2c5d34348281b4f3770234522029340330d3b`; snapshot: `/tmp/bsc-review/walking-decks-1-r2/`
- WD-01: fixed. A route map not pictured in both modes gets neutral words: "Routes to 9 schools" on the slide, in its picture's description and on the card, with no mode tag. Tested with a walking-only and a biking-only export through slide generation.
- WD-02: fixed. Each side's bars are dated by its own list: one span where the two agree, "(walking 2015–2024, biking 2019–2023)" where they differ, and only the side shown where the other has no bars. Tested.
- Also changed: the collision sketches are pictured, and opened, with `?area=all`, because a corner by the city line can have its crashes past it, and the picture then showed an empty circle (seen on the real decks). Asserted in `test_a_deck_shows_walking_beside_biking`.
- Verification: `make lint`, `make typecheck`, `tests/test_deck_both.py` and `tests/test_deck.py` pass.

## Verdict, walking-decks-1, round 2

- Tree: eae2c5d34348281b4f3770234522029340330d3b
- WD-01 resolved. The fallback route picture, heading and question use neutral wording. Both single-mode exports are covered.
- WD-02 resolved. The city and site decks label the walking and biking periods separately when they differ.
- Verification: The reverse diff check and 83 focused tests passed. I also checked both fixes together in synthetic city and site decks and traced the collision picture and link through the map's area filter. I did not rebuild real maps or inspect the live site.
- Findings: None open.
- Verdict: accepted
