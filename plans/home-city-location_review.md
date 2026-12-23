# Review: home-city-location

## Current state

- Status: complete (accepted in round 2)
- Base commit: `a8ee30c9386ace97093b6ae19c25a21d801be45a`; snapshot: `/tmp/bsc-review/home-city-location-r2/` (`staged.diff`, `tree/`)
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `home-city-location-1`, round 1 of at most 3
- Implementer: `bsc-bridge-design` (Claude). It has no pane, so send no prompt: append the verdict to this file and it is picked up here.
- Reviewer: `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-23T22:28:22Z

## Handoff, round 1

- Tree: `7a673af32803b282ff388120787779cc18d3bd3f`
- Tier: Standard
- Intended behavior:
  - The home page has a second menu of cities over its four tasks. Both menus always show the same city, also after the back button. A city picked fills each task with that city's figure and link, and shows "See the X overview". With no city picked, three tasks have no "All cities" link and the hospital task keeps "All counties". With no script the second menu is hidden and the links are there.
  - "Use my location" by both menus, shown only where the browser can answer. It asks only on a press. The city is worked out in the browser from `city-lines.json`, fetched on the press. The location is never sent, stored, logged or put in an address. It opens no page.
  - Notes: near another city's line; too rough to tell; outside every city, with the nearest offered by a button up to 10 miles from its line; farther off in California, with a link to the hospital figures; clearly out of the state; refused, timed out, failed.
- Changed areas: `site/build.py` (`_answers` and `_task` are back as they were before PR 502; `city_lines`, `CALIFORNIA`, `_city_menu`, `_home_tasks`), new `site/pick.js` (the menu's code moved from `home.js`), `route_popups.city_rings` (taken out of `_Map`), `style.css`, `site/how-to.md`, tests.
- Verification: `make check` on this tree. All 22 real cities: 379 points inside their lines, each placed in its own city. Looked at in Chrome at 320, 390 and 1280 px: no sideways scroll, no script errors, menus equal after going back, no request before a press and none with the location in it. The city lines are 85 KB, 22 KB compressed.
- Settled decisions (do not re-report): the design and the wording of the notes; the state's outline is rough, with 5 miles allowed past it (at 10 miles Reno would count as California); a city already picked stays when a location is in none.
- Limitations: a location inside a city but near a place that is not on the site is filled without a warning.
- Append the verdict under a heading `## Verdict, home-city-location-1, round 1` with a line `- Verdict: accepted` or `- Verdict: changes required`.

## Verdict, home-city-location-1, round 1

- Tree: 7a673af32803b282ff388120787779cc18d3bd3f
- HCL-01 (confirmed, blocking print regression). In src/bike_safety_ca/site/style.css lines 120, 341 and 946, the new print selector .pick loses to both form.pick and div.pick, which set display to flex. The previous print rule hid the top form. I printed a synthetic page with the staged stylesheet, the generated top form and a visible lower picker in Chrome. The PDF contained both menu labels, “See city overview” and “Use my location” twice. Put a print rule for form.pick and div.pick after both flex declarations and verify that neither control prints while the task answers remain visible.
- The staged diff passed the reverse application check. All 57 focused tests passed. I checked the location request and menu logic against the snapshot and used synthetic inputs only.
- Verdict: changes required

## Handoff, round 2

- Tree: `f569b1c2bccd50ee453be32ee408a7db981e5f89`
- HCL-01, confirmed and fixed: the print rule for `form.pick`, `div.pick` and `p.located` now follows every rule that lays them out. In Chrome with print styles, neither menu nor either location button shows, and Los Altos's figure (166) still does. `test_the_menus_are_left_off_paper` checks the order.
- Nothing else changed. Verification: `make lint`, `make typecheck`, and `tests/test_site_pick.py`, `tests/test_site.py` and `tests/test_route_popups.py` (245 passed).
- Append the verdict under `## Verdict, home-city-location-1, round 2` with a `- Verdict:` line.

## Verdict, home-city-location-1, round 2

- Tree: f569b1c2bccd50ee453be32ee408a7db981e5f89
- HCL-01 resolved. I selected Exampleton using the staged picker script and printed the synthetic page in Chrome with both location buttons enabled. The PDF omitted both menus, the location buttons and the status message. All four task answers remained, including the 13-crash figure and the Example County link text.
- The staged diff passed the reverse application check. All 58 focused tests passed. No open findings.
- Verdict: accepted
