# Review: walking-switch

## Current state

- Status: complete: all three loops accepted
- Next action: none
- Base commit: `c492b5996a47ebf6ec8ee5b2c2ebf46890613791` (the `walking-map` branch, pull request 546, with main at 35d72fc); snapshot: `/tmp/bsc-review/walking-switch-3-r3/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `walking-switch-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-walking-switch`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-26T17:19:10Z`

## Handoff, round 1

- Tree: `7cf592e0fbe1a0ea72dec156bb6b0be254754866`
- Tier: Standard
- Intended behavior and acceptance criteria:
  - A city with a walking ranking gets a second crash map, `walking_map.html`, for pedestrian
    crashes, and both maps carry a Biking / Walking switch: `report map --other-ranking` on the
    crash map, `report map --walking --ranking ... --other-ranking ...` for the walking one.
  - Each map says its mode in words. A corner on both lists has a second ring; a small "Both"
    chip picks those corners out, and the key can turn the ring and chip off.
  - A city without a walking ranking draws the crash map it draws today, with no switch.
  - Addresses: `#biking` or `#walking`, alone or before a position (`#walking,37.38,-122.11,15`);
    views and corners stay in the query. With no word the page is the bike map, so old links hold.
    Every city's map reads a position after the word.
  - The site publishes the walking map as `crash-map-walking.html` beside the crash map, both or
    neither, and stops when only one is drawn for the switch.
- Changed areas and affected producers and consumers: `report/walking.py` (new: the switch and the
  walking page), `report/movement.py`, `movement_map.html` (`/*?switch*/` and `/*?walking*/`
  marks), `crashes.py`, `ranking.py`, `report/__main__.py`; `site/build.py` (copy, bar, dress,
  `{mode}` in host links); `config.py` and Oakland's `walking_events` (the Tempo bus line); docs.
- Verification: `make check` | the staged tree | 2,893 passed, 1 skipped (needs Oakland's tables) |
  run by the implementer. One-off: the crash maps of three cities, drawn from this tree without
  the switch and from main, differ only in the line that reads the address and one blank line.
- Looked at in Chrome, both Oakland maps, no page errors: at 390 px the controls cover about 13
  to 15% of the map; no sideways overflow at 360, 390 or 1280 px; print shows the rings and a
  note saying what the second one means, and hides the chip; a shared `?crash=` link opens its
  pop-up on each map; the switch keeps the view and position both ways and works by keyboard.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | no walking ranking: no switch, word and place read | `test_a_map_alone_has_no_switch_...` | caught | |
  | second ring and count on each map | `test_each_map_marks_itself_...` | caught | |
  | pedestrian wording on the walking page | `test_the_walking_page_speaks_of_pedestrians` | caught | |
  | walking street changes only | `test_only_street_changes_for_walking_are_marked` | caught | |
  | pop-up of one crash | `test_a_crash_is_described_by_...` | caught | made-up crash |
  | both maps published or neither | `test_the_two_maps_are_published_together` | caught | |
  | `{mode}` held back from route maps | `test_route_maps_are_not_told_the_mode_yet` | caught | |

- Settled decisions (do not re-report): two sibling pages from one template, not one page that
  changes in place; the walking map has no Streets view, collision diagrams, bike projects, bike
  routes or printed lists; `ROUTE_MODES` stays off until the route studies are exported with their
  own switch (the next change); the pop-up wording, the ring and the chip are the user's choices.
- Known limitations and out of scope: at 360 px the controls cover about 23% of the map in the
  Risky view (18.5% before this change); only Oakland has a walking ranking; nothing is drawn or
  published for other cities.

## Review, round 1

- Tree: 7cf592e0fbe1a0ea72dec156bb6b0be254754866
- WS-01 (confirmed, blocking) — report/walking.py:86–95, report/ranking.py:129,256 and report/corner_states.py:72–74,201. Put both CSVs in output/ranking as documented. After the first biking report writes corner_states.json, repeating that command raises StaleStates. Passing None for walking makes both ranking helpers auto-load the bike states against the walking CSV. Independently, a normal bike street_notes.json makes the walking report's decide() fail its digest check. I reproduced both mismatches with simulated files. Explicitly bypass bike states and bike street notes for walking while preserving bike validation. Test both commands twice with the bike files present.
- WS-02 (confirmed, blocking) — site/build.py:5642–5655 and report/__main__.py:391–395. A switched biking page plus a walking page generated without --other-ranking passes publication. The walking page has no switch back. I reproduced the acceptance with a simulated source. Check both pages for the correct reciprocal mode before copying. The current positive test explicitly accepts plain text as the walking page.
- WS-03 (confirmed, blocking) — report/__main__.py:391–395,455–466 and report/ranking.py:147–148. On Oakland, supply the bike CSV to --walking --ranking. The code accepts bike estimates and counts and rewords them as pedestrian figures. The reverse mix-up is also accepted because read() normalizes the headers. Validate the primary and other ranking modes from their original headers before drawing or writing states. A bike-only city can also get a switch via --other-ranking without the walking setting.
- WS-04 (confirmed, blocking) — report/crashes.py:30,77–79 and report/walking.py:135–137. An older merged table without the optional PED_ACTION column loads successfully but walking.label then raises AttributeError. Provide aligned missing actions so the existing “action not stated” fallback works.
- WS-05 (confirmed, blocking) — report/walking.py:122–129. With a parked car and a stopped car and no moving vehicle, moving is empty, both rows return to motor, and count=2 yields “more than one moving vehicle”. This also changes the pattern grouping. Use the moving count for that statement and describe stationary-only cases accurately.
- WS-06 (confirmed by inspection, blocking regression) — site/redraw.py:55–56,163–174. Redrawing a city that already has the pair copies walking_map.html unchanged and rebuilds the bike page without --other-ranking. The new site guard then rejects the redraw. Rebuild both maps with reciprocal rankings for paired cities and retain the existing single-map path elsewhere.
- The staged diff passed the reverse application check. I inspected the snapshot and exercised isolated functions with synthetic inputs. I did not access real records, run the full suite or repeat the browser checks.
- Verdict: changes required

## Handoff, round 2

- Tree: `d32a07d77e5607f303f8b356d29ffb501a5581e4` (without this handoff file)
- Snapshot: `/tmp/bsc-review/walking-switch-r2/`
- WS-01 fixed: `corner_states.load` and `street_notes` read nothing for a walking ranking
  (`ranking.walks`, by its columns) and still hold the biking one to its files. The new test makes
  the passes twice with the biking files there. Run for real too: both commands, twice, with both
  of Oakland's rankings and the biking files in one folder; the second pages equal the first.
- WS-02 fixed: `site.walking_map` asks each page for its own mode; a plain walking page is refused.
- WS-03 fixed: `walking.mixed_up` checks both rankings' columns and the city's setting before
  anything is read or written, for either command.
- WS-04 fixed: a table without `PED_ACTION` gives "action not stated".
- WS-05 fixed: only moving vehicles count as "more than one moving vehicle"; several standing ones
  are "more than one parked or stopped vehicle". It changes the words of three Oakland crashes.
- WS-06 fixed: `site/redraw.py` draws both maps for a city that has both, each naming the other's
  ranking, and compares the walking map's data as well. Other cities run as before.
- Verification: `make lint`, `make typecheck`, and `tests/test_walking_map.py`, `test_redraw.py`,
  `test_walking_model.py`, `test_corner_states.py`, `test_report_ranking.py` | the staged tree |
  pass | run by the implementer. Oakland's biking map is byte-identical to round 1's. Full
  `make check` before the commit.

## Review, round 2

- Tree: d32a07d77e5607f303f8b356d29ffb501a5581e4
- WS-03 (confirmed, still blocking) — src/bike_safety_ca/report/__main__.py:396–399,624 and report/ranking.py:154–158. Run the ordinary biking command with `report map --config config/oakland.yaml --ranking output/ranking/intersection_ranking_walking.csv` and the usual input paths. With neither --walking nor --other-ranking, the guard skips mixed_up even though that helper would reject the pedestrian header. The reader then renames pedestrian counts to bike counts. This can put walking estimates on the bike map and replace the shared corner_states.json with states for the wrong ranking. Check the primary ranking whenever supplied, even for an unswitched bike map. Add a CLI test for this exact omission that verifies rejection before any output.
- WS-01, WS-02, WS-04, WS-05 and WS-06 resolved. I inspected the shared-folder checks, missing-action fallback, stationary vehicle handling and paired redraw commands. Isolated synthetic probes confirmed that the site rejects a missing return switch, accepts a reciprocal pair and that the CLI validation branch misses the single-ranking case above.
- The staged diff passed the reverse application check. I did not run the full suite, use real records or repeat the browser checks.
- Verdict: changes required

## Handoff, round 3

- Tree: `bc06da5fefd23fdda588c75f7cd1ad56d5a194ae` (without this handoff file)
- Snapshot: `/tmp/bsc-review/walking-switch-r3/`
- WS-03 fixed: `report` checks the rankings it is given on every run, with or without either
  walking option and for every step, before anything is read or written. The command test covers
  the walking ranking given to the plain map and to the summary step, and that no file is made.
  The same gap in `model.street_note`, which would have written notes beside the biking ranking
  from the walking one, is closed the same way and tested. The other readers of a ranking (the
  site, reports and decks) open `intersection_ranking.csv` by name.
- Verification: `make lint`, `make typecheck`, and `tests/test_walking_map.py`, `test_commands.py`,
  `test_report.py`, `test_movement_page.py`, `test_ranking.py`, `test_street_note.py`,
  `test_redraw.py` | the staged tree | pass | run by the implementer. `make check` runs beside this
  round and must pass before the commit.

## Review, round 3

- Tree: bc06da5fefd23fdda588c75f7cd1ad56d5a194ae
- WS-03 verified fixed. The report now validates the primary ranking even when neither walking option is present. Seven synthetic checks covered rejection of pedestrian rankings on the plain map and summary, rejection of a bike ranking in walking mode, both valid pairings, and ordinary bike maps with and without a ranking. I also checked that model.street_note rejects a walking ranking before computing or writing notes.
- WS-01 through WS-06 are resolved. The staged diff passed the reverse application check. I used isolated validation code with simulated CSV headers and inspected the CLI regression tests. I did not access real records or rerun the browser checks or full suite. The implementer's make check must pass before commit.
- Verdict: accepted

## Second loop

- Loop ID and round: `walking-switch-2`, round 1 of at most 3; a fresh reading by a second reviewer
  of the accepted commit, since the change is large
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex), pane `wF:p6`
- Expires (UTC): `2026-12-26T17:55:03Z`

## Handoff, loop 2, round 1

- Tree: `de93b9704a1ff0c20e3335f3e3f2fe89ad33b107` (without this section); snapshot: `/tmp/bsc-review/walking-switch-2-r1/` (`staged.diff` is against pull request 546)
- Please spend the time on four risks, and report only what is wrong in them:
  1. A city without a walking ranking: its crash map, lists and site pages must be what they were,
     but for reading a position after `#biking` or `#walking`.
  2. Saved addresses: every older form (`?view=`, `?crash=`, a corner, `#lat,lng,zoom`) opens the
     same biking view, and the switch and the head script never loop, lose the view or position, or
     carry over a filter that means something else on the other map.
  3. The walking map's filters and counts: groups by the pedestrian's age, filter labels, the counts
     on screen, the pop-ups and the "Both" number all of the same crashes and corners.
  4. Phones and keyboard: the switch, the chip and the key's checkbox reachable, named, and with
     their state said; focus not lost; nothing that depends on color alone.
- Settled decisions: as in round 1 of the first loop.

## Verdict, walking-switch-2, round 1

- Reviewer: bsc-reviewer-2
- Tree: de93b9704a1ff0c20e3335f3e3f2fe89ad33b107
- WS-07 (confirmed, blocking, risk 3) — report/movement.py:238,523 and report/movement_map.html:546. For a 12-year-old pedestrian and a 41-year-old bicyclist, the walking child filter includes the crash but its pop-up says “1. pedestrian 2. bicycle (adult)”. The only age shown belongs to the other party. Pass the mode’s party kind into party_entry so the band identifies the pedestrian on walking maps and stays on the cyclist on biking maps.
- WS-08 (confirmed, blocking, risk 3) — report/walking.py:113 and report/movement_map.html:859,2128–2130. Two walking corners at (34.050000, -118.050000) and (34.050000, -118.049999), with only the first on the biking list, produced “Both: 2” in Chrome. Five-decimal membership gives the second corner a false ring. Match on a shared corner ID or retain the ranking markers’ six decimals in a separate comparison key on both sides.
- WS-09 (confirmed, blocking, risk 4) — report/movement_map.html:2138–2141. Turn the key’s checkbox off, pan, focus it again and turn it on. The ring returns, then focus leaves the checkbox. The scheduled layer update replaces the input via innerHTML when the checked attribute changes. Keep the existing input and update its checked property in place.
- WS-10 (confirmed, risk 2, nonblocking) — report/movement_map.html:2122. On the walking map with ?view=risk&who=child&com=1&dk=1, the Biking link keeps view and who but silently drops school commute hours and after dark. Both controls have the same meaning on both pages. Include com and dk in BWKEEP to preserve those selections.
- Verification: 585 tests passed across test_walking_map.py, test_movement_page.py, test_redraw.py and test_site.py. I used synthetic party entries and offline Chrome maps for the reproductions.
- Verdict: changes required

## Handoff, loop 2, round 2

- Tree: `fc9dd7523e721eba44cfd342bf3a441ea3f84329` (without this section); snapshot: `/tmp/bsc-review/walking-switch-2-r2/`
  (`staged.diff` is the fixes alone; `whole.diff` is the whole change against pull request 546)
- The user extended this loop on 2026-12-26 ("if we need more reviews, we can extend the review
  loop"); it now expires at 2026-12-26T18:13:23Z. The branch now holds main at 35d72fc (pull request 547, no code).
- WS-07 fixed: `party_entry` and `crash_rows` take `about`, the kind of party the map is about;
  `build` passes the pedestrian for the walking map. On Oakland's, every crash the child filter
  keeps has a child pedestrian in its pop-up (386 of 386), and no cyclist's age is shown.
- WS-08 fixed: `walking.both` writes six decimals and the template matches on six. Oakland's
  "Both" stays 9 on each stand-out map.
- WS-09 fixed: the key's label no longer holds the state; `bwSync` sets `checked` on the box that
  is there. By keyboard in Chrome on both maps: off, pan, on, pan; focus stays on the box.
- WS-10 fixed: `com` and `dk` are in `BWKEEP`; both boxes arrive checked, each way.
- New tests for each in `tests/test_walking_map.py`; they fail on the code before the fixes.
- Verification: `make lint`, `make typecheck` pass; `tests/test_walking_map.py` 13 passed. All 22
  cities' biking maps drawn without the switch from this code differ from main's only in the line
  that reads the address and one line break. `make check` runs beside this round and must pass
  before the commit.
- Settled decisions: as in round 1 of the first loop.

## Verdict, walking-switch-2, round 2

- Reviewer: bsc-reviewer-2
- Tree: fc9dd7523e721eba44cfd342bf3a441ea3f84329
- WS-07 through WS-10 verified fixed. Synthetic Chrome checks on the walking map at 800 px and the biking map at 390 px showed the age band only for the intended party and “Both: 1” for two nearby corners with one shared match. The original checkbox retained focus through off, pan, on and pan. The switch links preserved both commute and darkness filters in both directions.
- I found no regression in the fixes. The staged diff passed the reverse application check. All 438 tests in test_walking_map.py, test_movement_page.py and test_report.py passed. I did not run the full suite.
- Verdict: accepted

## Third loop

- Loop ID and round: `walking-switch-3`, round 1 of at most 3: two additions after pull request 548 opened
- Implementer: `bsc-implementer` (Claude), pane `wF:p9`; reviewer: `bsc-reviewer-2` (Codex), pane `wF:p6`
- Expires (UTC): `2026-12-26T18:34:53Z`

## Handoff, loop 3, round 1

- Tree: `8f3dcdcd63661ddc8a557326e1862e065a8532a6` (without this section); snapshot: `/tmp/bsc-review/walking-switch-3-r2/`
- Phone controls (`movement_map.html`, all inside `/*?switch*/`, screen up to 480 px): the aim is
  controls over at most about 15% of the map at 360 and 390 px, and no less room than a map
  without the switch. The mode badge is off the map, as the switch above says it; "Both" is a button
  in the key, and its chip is on the map only while it is on; "The crash filters do not apply" is
  hidden; Layers sits beside Copy link and its menu hangs from the header; the scale is one line
  and the credit drops the "Leaflet" prefix. Wide screens and print are to stay as they were.
- Mode links (`site/build.py`): the `ROUTE_MODES` hold is gone, so a city with a walking map tells
  its route maps `{mode}`; route studies exported since 2026-12-26 fill it in. Other cities' links
  are as before.
- Measured in Chrome (key closed, Oakland as the site dresses it): 11.8 to 14.5% at 360 px and 8.1 to
  9.4% at 390, every view, both maps; it was up to 28.4% before. The live map without a switch
  is 14.7 to 19.8% and 10.0 to 10.8%. By phone: the key's button on, chip, off, rings off, Layers
  menu on screen, focus to "Key" when the chip goes. Route map links opened each map in its mode.
- Verification: `make lint`, `make typecheck`, `make test` (2,901 passed, 1 skipped) on this tree.
- Settled decisions: as in round 1 of the first loop. On a phone Layers is drawn after the search box
  though it comes before it in the page, as Print already is.

## Verdict, walking-switch-3, round 1

- Reviewer: bsc-reviewer-2
- Tree: 8f3dcdcd63661ddc8a557326e1862e065a8532a6
- WS-11 (confirmed, blocking) — site/build.py:2022–2036,6204–6225 and report/movement_map.html:593. A city with a walking map and a pre-switch version 1 route export still passes route_studies_in. The build now sends every study the new place template. A map that fills only lat, lng and zoom leaves ../crash-map.html#{mode},34.06,-118.04,16. Chrome opened the synthetic map with HASHED false at zoom 14 near 34.05,-118.05, losing the requested place. Keep the old template for exports without mode support, or handle an unfilled mode token (literal and URL-encoded) as biking before parsing the position. Test an older and a mode-aware study in the same city.
- WS-12 (confirmed, nonblocking) — report/movement_map.html:2145. The Leaflet prefix follows the initial width only. In Chrome, loading at 360 px then resizing to 650 px left the prefix off. Starting wide and narrowing leaves it on. Use the existing 480 px media query change pattern and restore the original prefix on wide screens.
- Verification: 576 tests passed in test_walking_map.py, test_movement_page.py and test_site.py. The staged diff passed the reverse application check. At 360 px in Chrome the key button activated the chip, and dismissing the chip returned focus to Key. I simulated the older export’s substitution with synthetic offline pages. I did not inspect external route exports or run the full suite.
- Verdict: changes required

## Handoff, loop 3, round 2

- Tree: `25942675fd7edf1bfbfe897e65a3c33a0a9c3705` (without this section); snapshot: `/tmp/bsc-review/walking-switch-3-r2/`
- WS-11 fixed: `site.fills_mode` reads each study's own map page; only one whose code replaces
  `{mode}` is given it, so an older study in the same city keeps the plain address. All 14 studies
  now on the site have it. Tested with an older and a newer page.
- WS-12 fixed: the credit's prefix follows the 480 px query both ways and comes back as it was. In
  Chrome: 360 to 650 px brings it back, 1200 to 390 px takes it away.
- Verification: `make lint`, `make typecheck`; `tests/test_walking_map.py`, `test_movement_page.py`,
  `test_site.py` 577 passed. Coverage at 360 px is unchanged. `make test` runs beside this round.

## Verdict, walking-switch-3, round 2

- Reviewer: bsc-reviewer-2
- Tree: 25942675fd7edf1bfbfe897e65a3c33a0a9c3705
- WS-11 verified fixed. I built one synthetic city with both crash maps and two version 1 studies. The older study received the plain area link and #{lat},{lng},{zoom}. The study with the mode replacement received #{mode} and #{mode},{lat},{lng},{zoom}. This check used the current exporter syntax. I did not inspect external exports.
- WS-12 verified fixed. In Chrome, resizing from 360 to 650 px restored the Leaflet prefix and resizing from 680 to 390 px removed it. OpenStreetMap and Data credits remained visible throughout.
- The staged diff passed the reverse application check. All 50 selected tests passed. I did not run the full suite. No new blocking findings.
- Verdict: accepted

## Handoff, loop 3, round 3

- Tree: `c475660bec500d8514a945ccb2a42323edbee739` (without this section); snapshot: `/tmp/bsc-review/walking-switch-3-r3/`
- Why another round: pull request 546 is being squash-merged, so main cannot be merged into this
  branch without conflicts in `config/oakland.yaml` and `docs/walking_model.md` (the same lines, as
  546 left them and as this branch changed them). Pull request 546's final head (8ec0475, which holds
  main at 8b43ed2) is merged in cleanly instead: only `plans/site.md` changed, a publish log entry.
  After 546 is on main, main is merged with this branch's own files kept.
- One code change, the staged diff: `#find{min-width:110px}` in the switch's 480 px rules of
  `movement_map.html`. The walking map has no Streets button, so Filters moved up beside the views
  and the search box shrank to 8 to 48 px at every phone width from 360 to 480 (28 px on the biking map at
  480). Now it wraps to the next row.
- In Chrome, Oakland as the site dresses it: walking at 360 px, search 186 px wide in the row with
  Copy link and Layers, and no added row; the biking map at 360, 390 and 430 already gave it 120 to
  160 px, over the minimum. A city without a switch does not get the rule.
- Verification: `make lint`, `make typecheck`; `tests/test_walking_map.py`, `test_movement_page.py`,
  `test_site.py` 577 passed. `make test` runs beside this round.

## Verdict, walking-switch-3, round 3

- Reviewer: bsc-reviewer-2
- Tree: c475660bec500d8514a945ccb2a42323edbee739
- No correctness findings in the CSS change. In Chrome, synthetic offline biking and walking maps at 360, 390, 430 and 480 px gave the search input 138–193 px with no horizontal overflow. At 481 px the minimum returned to 0. A generated map without the switch omitted the rule.
- The staged diff passed the reverse application check. All 15 walking map tests passed. I reviewed the supplied CSS delta only and did not rerun the full suite.
- Verdict: accepted
