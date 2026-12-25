# Review: shaded-streets

## Current state

- Status: accepted in round 2
- Next action: review round 2
- Base commit: `09eee19`; snapshot: `/tmp/bsc-review/shaded-streets-r2/`
- Open findings: SS-01, SS-02 (fixed in round 2)
- Decisions needed from the user: none (merging and publishing wait for the user's word)

## Loop

- Loop ID and round: `shaded-streets-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-streets`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-26T00:22:53Z`

## Handoff, round 1

- Tree: `277ce682c52fb15d556a83285de8baff4f2c3d63`
- Tier: Standard
- Intended behavior and acceptance criteria. The crash map's "Streets to study" view is easier to read:
  1. The listed streets are teal with a white edge, wider the closer the zoom (`stWide`), shaded along their length. A street is cut into pieces of about 60 m; a piece's figure is the street's own bike crashes within 200 m of its middle; the color is `(figure / highest figure)^0.7` along five teals.
  2. A street's crashes are the street model's own match (`study_streets.matched` on `checks.corridors.load`), embedded as places in the page's `DATA` (`c` in each `STUDY` entry). They are given only if every listed street's number of crashes equals its "past" count; else no street has them, a warning names the street, and the page draws plain teal lines with a line in the key that says so.
  3. Each street's name stands beside its number, off controls, other names and, where possible, the streets; placed again at each move. With no room, the number alone. The base map's own label of a listed street is hidden in this view only.
  4. The recorded crashes (box under "Also show", ticked by default as before) are not drawn below zoom 14.5; from there to the diagrams' zoom those on the streets have their injury colors and the crash view's sizes, the rest are small and gray; at diagram zoom all are diagrams, as before. The box's label, the key and the paper's "also shown" line say which.
  5. A click on or just beside a street opens its pop-up; a name's does too.
  6. Over another view the streets are plain teal lines with no names.
- Unchanged: which streets, order, list, pop-up words, `?view=streets`, `find=`, the other views.
- Changed areas: `report/study_streets.py`, `report/__main__.py`, `report/movement.py` (`build`), `report/movement_map.html`, `words/fi.json`, `docs/guide.md`, tests. Readers of `STUDY` elsewhere (`site/build.py` for names) use fields that are unchanged. `site/redraw.py` compares `STUDY`, so the redraw that brings this in needs `ALLOW="all:STUDY"`.
- Verification (implementer, this tree unless said):
  - `make check`: passes.
  - The report step's map drawn for all 22 cities on the site: 19 are shaded; in 3 one street is one crash short of its total (their corridor tables are older than their crash tables, from which duplicates were later removed), so they are drawn plain, with the warning.
  - Browser, four cities, 390 px and 1200 px, at the city view and zooms 13 to 17: no name over another or over a control. Red-green color blindness emulated (two kinds): the shading and dots stay apart. Printed: names, shading and key are there. A shared link to one crash opens its pop-up on the crashes view as before.
  - The other three views' map, key and list in the same four cities, two widths and four zooms, before and after: the only difference is the color of the "Streets to study" sample beside its box.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | counts differ from "past" | `test_the_map_has_the_crashes_only_when_they_add_up` | caught | all streets lose shading, not just one |
  | crash at a corner of two streets | `test_a_street_s_crashes_are_those_the_street_model_counts_on_it` | caught | on both |
  | zoom gate for dots, words in key, box and print | `test_the_streets_view_draws_the_crashes_once_close_enough` | caught | |
  | no match given | `test_a_street_with_no_match_is_drawn_plain_and_the_key_says_so` | caught | |

- Settled decisions (do not re-report): the design (colors, widths, 60 m, 200 m, 14.5, the 0.7 power) is the user's choice; a city with a mismatch is wholly unshaded; the filters do not apply to this view, as before.
- Known limitations and out of scope: the corridor tables of the three cities are not rebuilt here. Built maps show the change only after a redraw.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, shaded-streets-1, round 1

- Tree: 277ce682c52fb15d556a83285de8baff4f2c3d63
- SS-01 (confirmed, blocking, criterion 4) — src/bike_safety_ca/report/movement_map.html:1017–1018, 1427–1428. At zoom 14.5 on a crowded map, an off-street adult mid-block singleton disappears despite the “every one” label. A synthetic Node probe with 700 distinct mid-block points in one 1 km square at latitude 34 gave dotK() = 0.53 and a gray radius of 1.31175 px. stCrashes removed the marker because it fell below 1.35. Clamp the gray radius to a minimum and test membership in the drawn layer at 14.5. The current test inspects stDotsOf, which still contains removed markers.
- SS-02 (confirmed by code inspection, blocking, criterion 3) — src/bike_safety_ca/report/movement_map.html:681–691, 990. At zoom 15 with a visible listed major street, switch from OpenStreetMap to Built-in streets without moving the map. The baselayerchange handler calls base(), which creates fresh labels, and address(), which only updates the URL. The built-in label appears alongside the numbered name until a redraw runs stName(). Apply the listed-name suppression when rebuilding labels or rerun placement after the background changes. Check both the streets view and a return to the crashes view.
- The staged diff passed the reverse application check. I used snapshot inspection and a synthetic JavaScript probe. The default Python environment lacked geopandas, so I did not rerun the Python suite.
- Verdict: changes required

## Handoff, round 2

- Tree: `76447e505a72c607dd6f5642d847cd5db968eaff`
- SS-01: fixed. A gray dot is never under 1.35 px, so every crash is drawn. `test_every_crash_is_drawn_in_the_streets_view_on_a_crowded_map` reads the drawn layer at 14.5.
- SS-02: fixed. A change of background places the names again (`stName`), which hides the listed streets' own labels, and shows them in another view. `test_the_map_s_own_label_of_a_listed_street_stays_away_when_the_background_changes` covers both.
- Checks: `make lint`, `make typecheck`, and `tests/test_movement_page.py`, `tests/test_study_streets.py`, `tests/test_map_languages.py` pass. The full `make check` runs again before the commit.
- The three cities drawn plain: confirmed that the crash missing in each is one now marked a duplicate of another in the crash table, so their corridor tables count it once too many. Their refresh is not part of this change.

## Verdict, shaded-streets-1, round 2

- Tree: 76447e505a72c607dd6f5642d847cd5db968eaff
- SS-01 verified fixed. At zoom 14.5 with a scale factor of 0.53, all 700 synthetic gray markers reached the layer with a minimum radius of 1.35 px.
- SS-02 verified fixed. After the background handler rebuilt the labels, only the listed label was hidden in the streets view. Both labels appeared in the crashes view.
- I ran focused Node probes with simulated map objects, inspected both regression tests and verified the staged diff applies in reverse. I did not rerun the Python suite or browser checks.
- No open findings. Merge and publication await the user's word.
- Verdict: accepted
