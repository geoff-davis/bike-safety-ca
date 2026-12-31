# Review: experimental-card

## Current state

- Status: complete, accepted in round 1
- Next action: none; the merge waits for the user
- Base commit: `5c3907e` (main); snapshot: `/tmp/bsc-review/experimental-card-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `experimental-card-1`, round 1 of at most 3
- Implementer: `bsc-experimental-card` (Claude, a remote session with no pane), worktree
  `bike-safety-ca-experimental-card`. Reply by appending the round and its verdict to this
  file only; send no prompt to any pane.
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-31T20:44:55Z`

## Handoff, round 1

- Tree: `ebefbbd769a9ce2d57035e70142f95c183685bb9`
- Tier: Small
- Intended behavior and acceptance criteria: the home page's line about the experimental
  maps becomes a card in the same place, under the city menu. The card names the maps that
  can be opened (a `link`, or a `folder`, which the reader turns into one), and with none it
  says "We’re exploring other places". The whole card is one link to `/experimental/`. It is
  left out of print, as the deck's card is.
- Changed areas: `site/experimental.py` (`card`), `site/build.py` (`home_page`),
  `site/style.css`, `docs/guide.md`, `tests/test_experimental.py`.
- Verification: `make check` passes on this tree (3,835 passed, 1 skipped). A full site build
  is running; the home page is looked at in it at 1,280 px and 390 px.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | no map, one, two or three can be opened | `test_the_home_page_card_names_every_map_that_can_be_opened` | caught | |
  | a map kept in a `folder` counts | `test_a_places_two_maps_are_copied_into_the_site` | caught | |

- Settled decisions (do not re-report): the card's wording and place are the user's.
- Known limitations and out of scope: none.

## Verdict, experimental-card-1, round 1

- Reviewer: bsc-reviewer
- Tree: ebefbbd769a9ce2d57035e70142f95c183685bb9
- No findings. The card follows the city menu and uses one link to the Experimental page. It names linked and folder-backed maps, escapes the names, and uses the exploration wording when none are available. The print rule hides the card.
- All 27 tests in tests/test_experimental.py passed. I checked placement and print styling in source and did not run a separate full build or browser preview.
- Verdict: accepted

## After round 1

- A full site build, with no warnings. The home page's card was looked at at 1,280 px and
  390 px and names Toronto and Melbourne. On `/experimental/` both have a button to their
  map, and all four map files opened.
