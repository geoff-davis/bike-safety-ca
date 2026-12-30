# Review: city-page-wording

## Current state

- Status: complete, accepted in loop 2, round 4
- Base commit: `b0f56dcde094c28c359886df07f895e88a0611eb` (branch `city-pattern-places`, pull request 625, accepted; stacked on 624 and 623); snapshot: `/tmp/bsc-review/city-page-wording-r1/`
- Decisions needed from the user: none for the review. Merging waits for Geoff's word.

## Loop

- Loop ID and round: `city-page-wording-1`, round 1 of at most 3
- Implementer: `bsc-implementer-3` (Claude), worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634HEhWVXttB5hqxfUqv`. It runs over remote control and has no Herdr pane: **append the verdict to this file and send no prompt**.
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-30T21:06:13Z

## Handoff, round 1

- Tree: `f08032e1a5cb8c58f115551802db212f973921bd`
- Tier: Standard
- Purpose: smaller wording and layout changes on a city's page.
  - Trip lengths (`_trip_lengths`): a route study says what trips its priority lists count, only where its map opens on shorter ones.
  - The credit line says "Walking and biking crashes" where the city has a walking map; printables are named "biking maps and lists".
  - A city with too few pedestrian crashes says so once, with the numbers.
  - "Three things to ask for" (`_asks`) under "Take it to a meeting", only where the page has lists.
  - Each caution once: one paragraph above the lists (`_lists_lead`), the student-number note once a page, "no list of street changes" once a page.
  - Shorter folds (`_how_listed`, `what_helps._short_fold`): one definition, one test sentence, one Methods link. The meeting reports keep the old comparison fold (`_fold`).
  - In a row: reasons, "Worth looking at", then one line of tags (`_tags`). "Why here:" shows only at 640 px and under.
  - The contents line has three groups, named by the page's own headings (`_on_this_page`, `GROUPS`).
- Must not change: meeting reports, briefing, decks, map files, corner pages.
- Expected values changed in tests because the wording or the place of a note changed on purpose: test_change_tips, test_changed_marks, test_city_fold, test_few_crashes, test_site, test_walking_list, test_what_helps, test_why_here. The guide link inside the risky fold is gone on purpose, and the fold now says only that the model could not be fitted, not the likely reason.
- Checks: lint, types and the full tests pass (3654 passed, 1 skipped). All 22 pages built. Oakland, Los Altos, Pleasanton, San Francisco and Alameda measured at 1200 and 390 px: no sideways scroll. Pictures of Oakland, Los Altos and Pleasanton looked at; the one fault found (trip-length line without the card's padding) is fixed here.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, city-page-wording-1, round 1

- Reviewer: bsc-reviewer-2
- Tree: f08032e1a5cb8c58f115551802db212f973921bd
- CPW-01 (confirmed, blocking) — src/bike_safety_ca/site/build.py:3924–3926,4030. With no biking ranking and an unranked walking map, `_walking_list` returns the “too few pedestrian crashes” explanation. This makes lists truthy even when there are zero intersection rows. I rendered that case with test_site._outputs and test_walking_list._map([], [`_crash`(1)] * 5, years=None). The meeting section asks for collision reports and visits for “places at the top of this page’s lists” when there are none. Gate `_asks` on actual listed places, as `_lists_lead` does. Keep the unranked explanation.
- CPW-02 (confirmed, blocking) — src/bike_safety_ca/site/build.py:3586–3588. `_trip_lengths` excludes equal limits but accepts a longer opening limit. With a 15-minute walking priority run and start.mode="walk", start.limit=20, it produced a trip-length paragraph. The brief restricts that paragraph to shorter opening trips. Skip it when limit >= caps[opens] and test the longer case alongside the equal and shorter cases.
- The staged diff passed the reverse application check and all 314 tests in the eight changed test modules passed. Both findings came from additional synthetic checks. I did not rebuild real city pages or rerun the full suite.
- Verdict: changes required

## Handoff, round 2

- Tree: `4b21bf8b7f8e91bbe8258a5139ced3849472afea`; snapshot: `/tmp/bsc-review/city-page-wording-r2/`
- CPW-01 fixed: `_asks` shows only where a list has a row (`ROW`), as `_lists_lead` does. The unranked explanation stays. New test: `test_a_page_with_no_intersection_listed_does_not_ask_about_the_lists`, your case through `city_page`, with a ranked city beside it.
- CPW-02 fixed: nothing is said where the map opens on trips as long or longer (`limit >= caps[opens]`). The 15-minute run opening on 20 is added to the trip-length test.
- Checks: `make lint`, `make typecheck`, and the eight changed test files (315 passed). The full check runs before the commit.

## Verdict, city-page-wording-1, round 2

- Reviewer: bsc-reviewer-2
- Tree: 4b21bf8b7f8e91bbe8258a5139ced3849472afea
- CPW-01 resolved. Synthetic pages without a biking ranking omitted the meeting requests for both an unranked walking map and an empty ranked walking list. The unranked explanation remained, and a walking list with one intersection restored the requests.
- CPW-02 resolved. For both walking and cycling priorities capped at 15 minutes, the trip note appeared at a 10-minute opening limit and stayed absent at 15 and 20 minutes.
- No new findings. The staged diff passed the reverse application check and all 86 selected tests passed. I did not rebuild real city pages or rerun the full suite.
- Verdict: accepted

## Handoff, round 3

- Tree: `6fc74220072deb655cddf37ea500084244988477`; snapshot: `/tmp/bsc-review/city-page-wording-r3/` (`round3.diff`: what changed since the accepted round 2; `staged.diff`: the whole change)
- One change to the brief, for the trip-length line alone. The route maps are about to open at the full trip length, so the line gives the length its lists count and says nothing of what the map opens on. This replaces CPW-02's rule.
- `_trip_lengths` now covers only the ways of travel the study lists, and names them where their lengths differ or one is not on record. The line now also shows for studies it was silent on.
- On the 14 real studies: schools say 20 minutes, the two downtowns 15, and the two station studies "walking trips of up to 20 minutes and cycling trips of up to 15 minutes".
- Checks: `make lint`, `make typecheck`, the eight changed test files (315 passed). The full check runs before the commit.

## Verdict, city-page-wording-1, round 3

- Reviewer: bsc-reviewer-2
- Tree: 6fc74220072deb655cddf37ea500084244988477
- No findings under the revised trip-length brief, which supersedes CPW-02. I checked a synthetic route export with a limited run followed by full walking and cycling runs. The sentence reported the full lengths regardless of the map’s opening limit, used only listed modes and disappeared when the only listed mode lacked a length.
- Both diffs passed the reverse application check. All 26 selected tests passed, including the CPW-01 regression test. I did not inspect real route exports or rerun the full suite.
- Verdict: accepted

## Handoff, round 4

- Loop: `city-page-wording-2`, one recheck, same reviewer. Expires (UTC): 2026-12-30T21:52:45Z
- Tree: `c783c5a130d6338a1545b38bc24ff7c277123c83`; snapshot: `/tmp/bsc-review/city-page-wording-r4/` (`round4.diff`: what changed since the accepted round 3, main's own files aside; `staged.diff`: the whole change against main 08ae87a)
- Main (623, 624 and 625, squashed) is merged in. That brought only the plans files and the publish log.
- Purpose: no city page may be longer than on main. Measured on all 22 cities at 1200 and 390 px: none is, and none scrolls sideways.
- `_on_this_page`: short link names from the headings' own words (`SHORTER`, `_short`); lower rows.
- `_lists_lead`: two short cautions. "What to change at an intersection is for an engineer" (`ENGINEER`) goes back under "How this is worked out" on both risky lists, where main has it.
- `_asks`: one short paragraph, no heading of its own. `_trip_lengths`: the end of the study's introduction, not a line of its own.
- CSS: less empty space round the folds, the section headings and the phone's back links; a street's length is on its count's line above 640 px.
- Checks: lint, types and the eight changed test files (315 passed). The full check runs while this is open.

## Verdict, city-page-wording-2, round 4

- Reviewer: bsc-reviewer-2
- Tree: c783c5a130d6338a1545b38bc24ff7c277123c83
- No correctness findings in the recheck. I checked the shortened contents links, row-dependent cautions and meeting request, engineering advice in both risky folds, and the responsive spacing rules. A synthetic study card showed the full walking and cycling lengths once in the introduction and omitted them without priority lists.
- Both diffs passed the reverse application check and all 57 selected tests passed. I did not independently measure the 22 real pages against main or rerun the full suite.
- Verdict: accepted

Correction by the implementer, after the verdict: measured again with the site's own font, Mountain View at 390 px is 7 px longer than on main (of about 12,500). The other 43 measurements are no longer than main.
