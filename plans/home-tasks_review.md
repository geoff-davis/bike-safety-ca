# Review: home-tasks (#306, homepage common tasks)

## Current state

- Status: complete (accepted round 1; HT-01 pre-existing, not in this change)
- Next action: bsc-reviewer reviews round 1
- Base commit: `091950deaae42d653f8f6d0133d326dc7a2986ae`; snapshot: `/tmp/bsc-review/home-tasks-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `home-tasks-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-home-tasks`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-13T03:47Z`

## Handoff, round 1

- Tree: `cba32e35c0bacb5d502bd83484e6f5848508ef88`
- Tier: Standard
- Intended behavior and acceptance criteria: issue #306. The home page keeps its search and its directory table, and gains, between the headline figures and the table, "Start with a task": four cards in the guide's words (`HOME_TASKS`: check a street or intersection, find intersections to investigate, look at walking and cycling routes, find bicycle injury figures). Each links straight to where it starts: the table (`#cities`) for crash maps and risky intersections, "Cities side by side" (`region/index.html`, when more than one city), every city with a route study (`<city>/index.html#routes`), California (`state/index.html`) and each county with hospital figures (`county/<id>/index.html`); plus "How, step by step" to the guide section when the guide has it (`_in_guide`). A card with no links is left out. Below the figures, `_coverage()` says the total counts police-recorded crashes at places in the cities listed, that the latest year differs by city (with the range) or names the one year, and that hospital figures count county residents.
- Changed areas: `site/build.py` (`HOME_TASKS`, `_home_tasks`, `_coverage`, `home_page`), `site/style.css` (tasks grid, link padding for touch), `tests/test_site.py` (two new tests; one order assertion now finds the city's row in the table by its `<th scope="row">`, since the tasks link the city page earlier on the page).
- Pattern inventory: none (one page).
- Verification: `make check` | staged tree | 1865 passed | none | bsc-implementer-5. Real site built to a temp folder; home page screenshots at 1280, 390 and 320 px: four columns on desktop, stacked cards on phone, links ~43 px apart vertically, no horizontal overflow; directory table unchanged below.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | only cities with routes listed | test_the_home_page_starts_with_four_tasks | caught | Plainville absent |
  | guide link only when the guide has the section | same | caught | |
  | records end in one year vs several | test_the_home_page_says_when_cities_records_end_in_different_years | caught | |
  | single city → no region link | not exercised | not exercised | `len(shown) > 1` as the existing region link |

- Settled decisions (do not re-report): the routes card lists every city with a route study (San Francisco's is stations), so it is titled "Look at walking and cycling routes" while linking the guide's "Look at routes to a school" section; search stays first in the hero.
- Known limitations and out of scope: no publish.

## Verdict, home-tasks-1, round 1

- All 129 site tests passed. Synthetic builds verified directory and route anchors, county and statewide links, and omission of the regional link for one city and the routes card for no studies. The supplied guide resolved all four task sections. No blocking findings.
- HT-01 (confirmed, pre-existing, nonblocking) — `src/bike_safety_ca/site/build.py:2172`. Keeping only Plainville in the two-city fixture while retaining Example County's hospital configuration leaves a missing county link on the state page. The new home cards correctly exclude that county. The unchanged state page lists every configured hospital county even though the build only writes county pages for counties with a listed city.
- Verdict: accepted
