# Review: walking-switch

## Current state

- Status: complete, accepted in round 3
- Next action: none (open the pull request; the user decides on merging)
- Base commit: `2661beedaab6112b7f18dfff1dc1b4671e187605` (the `walking-map` branch, pull request 546, reviewed as `walking-model`); snapshot: `/tmp/bsc-review/walking-switch-r3/`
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
