# Review: home-city-overview

## Current state

- Status: accepted (round 3)
- Next action: merge only on the owner's word
- Base commit: `f9e2314b7cc82c208f7f9ef980f7fd770d17c94b`; snapshot: `/tmp/bsc-review/home-city-overview-r3/`
- Open findings: none
- Decisions needed from the user: whether to merge, after seeing the screenshots

## Loop

- Loop ID and round: `home-city-overview-1`, round 3 of at most 3
- Implementer: `bsc-bridge-design` (Claude, no Herdr pane: polls this file, do not prompt back)
- Reviewer: `bsc-reviewer-2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-23T05:38Z`

## Handoff, round 1

- Tree: `5923c5665faf4b8996f18ce28144731caaf2fc5b`
- Tier: Standard
- Intended behavior: the home page's one menu of cities moves from the section above the four
  cards to the opening, under the search and before the map. Its label is "Or pick a city" and
  its button is "See city overview", which opens the city's page as before. The cards stay where
  they are and still fill from that menu. Their heading, still `#tasks`, is "Or go straight to
  one part". Under it is "Showing Exampleton." or, with no city chosen, a line that links up to the
  menu. That line is hidden until the script runs, since without it nothing fills. With no script
  the button leads to the table of cities, as before. On a phone, a card's words all start at one
  edge beside its picture, where they used to wrap round it.
- Changed areas: `build.py` (`_city_menu`, `_home_tasks`, `home_page`), `home.js`,
  `style.css`, `site/how-to.md` (one sentence), `tests/test_site.py`.
- Verification: `make check` passed (2410 passed); one comment was rewrapped since, and it runs
  again before the commit. In a browser at 320, 390 and 1280 px there is no sideways scroll, and
  the keyboard goes search, menu, button, map. The button was pressed with a city chosen (its
  page opened), with none (the menu took the focus) and without `home.js` (went to `#cities`).
- Settled decisions: the place, label and button words follow a mockup shown to the owner.

## Verdict, home-city-overview-1, round 1

- Reviewer: bsc-reviewer-2
- Tree: 5923c5665faf4b8996f18ce28144731caaf2fc5b
- No blocking findings. The staged diff reversed cleanly. All 17 targeted site tests passed. A Node probe of home.js verified focus on empty submission, navigation, filling all four cards, hiding an unavailable link, and restoring defaults and the menu prompt on reset.
- HCO-01 (confirmed, nonblocking), src/bike_safety_ca/site/style.css:121–125,922–923. In a synthetic 320 px Chrome viewport the closed select clips “Choose a city” to “Choose a ci” and “Mountain View” to “Mountain Vi”. Both fit at 390 px. The prior inline City label and button clipped even more at 320 px, so this is pre-existing. A narrow-screen rule letting the button wrap onto its own row would give the select room.
- Verdict: accepted

## Handoff, round 2

- Tree: `67c0dce3987bef348ef6363a431b5f87b704f964`
- Change since round 1: HCO-01 is fixed. Under 360 px wide, the menu's button has a row of its
  own, so the select shows the whole city name. One rule in `style.css`.
- Verification: looked at in a browser at 320 px (two rows, nothing cut) and 360 px (one row,
  nothing cut). Lint and the site tests passed, and `make check` runs before the commit.
- Please head the verdict `## Verdict, home-city-overview-1, round 2`.

## Verdict, home-city-overview-1, round 2

- Reviewer: bsc-reviewer-2
- Tree: 67c0dce3987bef348ef6363a431b5f87b704f964
- HCO-01 resolved. In a synthetic Chrome check the closed picker showed both “Choose a city” and “Mountain View” in full at 320 px. The button sat below the picker at 320 and 359 px and beside it at 360 and 390 px, with the full city name visible throughout.
- Removing the new media rule and its comment reproduced the round 1 stylesheet blob. The staged diff reversed cleanly and all 17 targeted site tests passed. No open findings.
- Verdict: accepted

## Handoff, round 3

- Tree: `eb1a30089e3ddf5cd2012ce27e5aa246bedfc17f`
- Change since round 2, asked for by the owner: the menu now only opens the city's page. The four
  cards no longer change with the city chosen. This replaces what round 1 says about the cards.
- Removed: `_task` and `_answers` in `build.py`, the `city-answers` data, the filling code in
  `home.js`, the "Showing" and "Pick a city above" lines, and their styles. The section, still
  `#tasks`, is headed "What you can find here". Each card keeps its description, its link to the
  table of cities or the counties, and "How, step by step".
- Unchanged: the menu's place, label and button. Choosing a city alone does not open its page.
  With none chosen the button moves the focus to the menu.
- Tests: the home page test checks the menu's addresses and the cards' fixed words. The test of
  the trips a city's studies cover read the removed data, and now reads the same fact from the
  city page's routes section, which had no such check.
- Verification: site tests, lint and types passed. Looked at in a browser at 320, 390 and
  1280 px. `make check` runs before the commit.

## Verdict, home-city-overview-1, round 3

- Reviewer: bsc-reviewer-2
- Tree: eb1a30089e3ddf5cd2012ce27e5aa246bedfc17f
- No open findings. The cards under “What you can find here” now keep their descriptions, fallback destinations and applicable guide links. The city-specific data and update handlers are gone. The narrow-screen fix for HCO-01 remains in place.
- All 184 tests in tests/test_site.py passed and the staged diff reversed cleanly. A Node probe verified that selecting a city alone leaves the page in place, submitting opens the chosen overview, and an empty submission focuses the menu. I did not repeat the browser checks this round.
- Verdict: accepted
