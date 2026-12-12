# Review: city-pdf-fit

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `2c52f4d379f30ec7a6e0ee3db48453a5e2317852`; snapshot: `/tmp/bsc-review/city-pdf-fit-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `city-pdf-fit-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-city-pdf-fit`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-12T23:00Z`

## Handoff, round 1

- Tree: `49856dc133733cefea3c2871d6c2ca6de3c92fae`
- Tier: Standard
- Intended behavior and acceptance criteria (GitHub issue #302): a citywide
  print of the crash map shows every crash the filters keep, and page 1 agrees
  with the side column's "In view". Before, each city's `city` framing had a
  fixed centre and zoom, so the print of an elongated city lost crashes
  (Los Altos 151 of 166, Palo Alto 505 of 521).
  1. Every config's `{name: city, centre: [...], zoom: N}` becomes
     `{name: city}` (33 files; held_back ones too). With no centre or zoom the
     print opens on the city framing (`fitCity`).
  2. `movement_map.html`: `fitCity` records where it left the map (`cityAt`).
     `toPrint`, when the crashes view is still where that framing left it (same
     zoom, centre within 2 px, no `#lat,lon,zoom` in the address), frames the
     paper again on every crash the filters keep (`fitTo(..., {maxZoom: 14})`,
     the same padding as any print, 24 px, more than the largest circle's 16 px
     radius). Any other view (moved map, address framing, corner link) keeps the
     old zoom-out, an intentional crop.
  3. A crashes print whose map shows fewer than the filters keep adds a line
     under the title: "The map shows N of these M crashes; the rest lie outside
     it." `draw` keeps the counts in `inViewN`.
  4. `site/new_city.py` suggests `{name: city}`, drops its `--zoom` option, and
     warns whenever the print shows fewer than all; `docs/adding_a_city.md`
     follows; Oakland's config comment on zoom 12 is replaced.
- Changed areas: `report/movement_map.html` (`cityAt`, `inViewN`, `fitCity`,
  `toPrint`), configs, `site/new_city.py`, docs, tests
  `test_movement_page.py`, `test_new_city.py`.
- Verification: `make check` | staged tree above | 1842 passed | none |
  bsc-implementer-4. Real Chrome: the built site's crash map pages for Los Altos,
  Palo Alto, Berkeley and San Francisco, patched with this template diff and
  printed headless with no address framing (as `{name: city}` now prints):
  166/166, 521/521, 1,318/1,318 and 5,721/5,721 in view, no crop line, page 1
  shows the whole city filling the map. With the old Los Altos and Palo Alto
  framings in the address: 151/166 and 505/521, and page 1 now says "The map
  shows 151 of these 166 crashes". First try found the centre drifts a
  fraction of a pixel after the framing (resize), hence the 2 px comparison.
  The phone layout is untouched (print path only); a shared link to a crash
  carries a corner or address framing, so it keeps the zoom-out path.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Opened on city framing, printed | new test `opened` | caught | one refit, 3 points, maxZoom 14, no crop line |
  | Map moved by reader | new test `moved` | caught | no refit, crop line 1 of 3 |
  | Address framing | new test `address` | caught | no refit, crop line |
  | Old expectation (framed print zoomed out) | `test_a_print_leaves_the_view...[framed]` | updated | now refits, as risk did; view restored exactly after |
  | new_city hint | `test_the_command_reads_the_city_print` | caught | |

- Settled decisions (do not re-report): the fix keeps intentional crops and
  labels them instead of refusing them (issue text). Configs under `held_back/`
  are changed too, so a later run of them prints whole.
- Known limitations and out of scope: the PDFs on the site change when the
  cities are rerun with `report --pdf`.
- Reviewer: please end with the template line `- Verdict: accepted` or
  `- Verdict: changes required`, naming round 1.

## Verdict, city-pdf-fit-1, round 1

- CPF-01 (confirmed, blocking) at `src/bike_safety_ca/report/movement_map.html:1369` and `:1553`. When the city has no crashes inside its limit, `fitCity` is skipped and the opening view never gets a `cityAt` marker. With two synthetic crashes in the margin at opposite ends of the city, opening with `?area=all` and no map framing printed 0 of 2 in Chromium. Page 1 called it a crop although the reader had left the map at its opening position. Record the untouched opening view even when there are no in-city crashes to fit, so the paper can frame every crash the selected filters keep.

The reverse staged-diff check passed, all 33 updated configs loaded their automatic `city` framing, and all 585 targeted tests passed. In synthetic Chromium PDFs, the normal opening and mixed city-and-margin case showed 3 of 3 and 5 of 5. An explicit framing and a shared crash link each showed 1 of 3, and the crop line on page 1 matched the counts in both.

- Verdict: changes required

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/city-pdf-fit-r2/`
- Tree: `35abde1e90ce4e2ef2bf4a34f6c21e3b96f77760`
- CPF-01 fixed: the opening chain gains a last branch. With no address framing,
  no crash or corner come to, crashes view, and no city crash to fit, the
  untouched opening view is recorded as `cityAt`, so its print is framed on
  every crash the filters keep. New test
  `test_a_city_with_no_crash_inside_its_limit_prints_every_crash_it_shows`:
  two margin crashes at opposite ends, no opening fit, one print fit on both
  (maxZoom 14), no crop line.
- Checks: `make lint`, `make typecheck` clean; `pytest tests/test_movement_page.py`
  318 passed.
- Reviewer: please end with `- Verdict: accepted` or `- Verdict: changes
  required`, naming round 2.

## Verdict, city-pdf-fit-1, round 2

- CPF-01 resolved. The original synthetic Chromium case with two margin crashes and no in-city crashes now shows 2 of 2 with `?area=all` and no crop line. The city-only filter on the same map shows 0 of 0.
- The ordinary city and mixed-area prints showed 3 of 3 and 5 of 5. An explicit map framing and a shared link to a margin crash kept their intended crops, with page 1 counts of 1 of 3 and 1 of 2 matching the printed report.

The reverse staged-diff check and all 586 targeted movement-page, new-city, config, and site tests passed.

- Verdict: accepted
