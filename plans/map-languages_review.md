# Review: map-languages

## Current state

- Status: accepted in round 3
- Next action: open the pull request; merge waits for the user
- Base commit: `f3cecf6` (main); snapshot: `/tmp/bsc-review/map-languages-r3/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-languages-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-map-languages`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-24T22:50:24Z`

## Handoff, round 1

- Tree: `762ef26c26a0e1b1f652dea96dbdcc9015916c43`
- Tier: Standard
- `staged.diff` is the whole branch against main, not the last commit alone: the earlier
  commits on the branch were pushed without a review.
- Intended behavior and acceptance criteria: three things a place other than California can ask
  of the crash map (`Place`), with California's pages staying byte for byte as they were:
  1. `severity` with deaths alone: one dot colour, a black dot where someone died, and no words
     about serious or minor injuries.
  2. `calm`: on a map under 500 px wide with more than 150 marks in view at city zoom, corners
     with one crash and mid-block dots are left out, except deaths, and a note says so. Paper
     shows every crash.
  3. `languages` and `words`: one file holds a whole page per language, with a toggle. It opens in
     the remembered choice, else the browser's first listed language that it has, else English.
     A word without a translation stops the build.
- Changed areas:
  - `report/movement_map.html`: new marks `deaths`, `worst`, `calm`, `own` (page not in
    English), `langs`; resolved by `movement.for_place`.
  - `report/words.py` (new): reads the template's text and script strings, puts a language's in
    their place, translates what the records and `ranking` say (`Data`), and joins the pages
    (`together`).
  - `report/words/`: `fi.json` (the Finnish), `code.json` (strings that look like text and are
    not), `short.json` (text that does not look like it).
  - `report/movement.py` (`page`), `report/places.py` (the new fields).
  - Two tests that read the raw template now read California's version of it.
- Verification:
  - All 22 site cities with PYTHONHASHSEED=0: 582 files, 22 maps, 0 differ from the baseline
    made on main before this work. PDFs were not printed. Run with this template; afterwards only
    `fi.json`, `short.json` and tests changed, which California's pages do not read.
  - `make check`: passed on this tree (2,662 tests).
  - Browser, on a made-up busy city at 390 px: both languages, the toggle by a click (view and
    zoom kept), the filters open in Finnish, a shared link to a crash, and print (English).
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | any English left on another language's page | `test_no_english_is_left_on_the_page` | caught | not exercised: streets view, changed corners |
  | a missing word, sentence or piece | `test_a_missing_word_stops_the_build`, `test_a_sentence_the_table_lacks_stops_the_build` | caught | |
  | every sentence of `why_lines` and `stands_out` | `test_every_sentence_of_the_ranking_is_said_in_finnish` | caught | with years known |
  | starting language, refused storage | `test_the_file_opens_in_the_reader_s_language` | caught | |
  | deaths alone, calm | `tests/test_other_place.py` | caught | |

- Settled decisions (do not re-report):
  - Both pages are whole in one file, about twice the size, so that it works offline and as an
    attachment.
  - A sentence for serious injuries, for a corner near a school, or for a ranking without its years
    is not in the Finnish table. Such a page stops with an error naming the sentence.
  - The quality of the Finnish is for the user to judge. Report only wording that says something
    other than the English.
- Known limitations and out of scope: no Finnish city is added here. The calm view is off for
  California.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| ML-01 | Major | Yes | `words.py`, `movement.py` | fixed | round 2 |
| ML-02 | Major | Yes | `movement_map.html` (key) | fixed | round 2 |
| ML-03 | Major | Yes | `movement_map.html` (`makeOv`) | fixed | round 2 |
| ML-04 | Major | Yes | `words.py`, `movement_map.html` (address) | fixed | rounds 2 and 3 |

## Verdict, map-languages-1, round 1

- Tree: 762ef26c26a0e1b1f652dea96dbdcc9015916c43
- ML-01 (confirmed, blocking) in `report/movement.py:1148–1182` and `movement_map.html:804`. The Finnish build accepts untranslated reader text in the base fills. With warnings=["Report gap."] and a May 2021 event labelled "New crossing", the Finnish warning panel still says "Report gap." and the timeline says "May 2021: New crossing", even with both translations supplied in Place.words. Changed-corner text and street notes also pass through unchanged. Translate these fields and the event month, or fail the build when the text is unsupported. Preserve names and URLs.
- ML-02 (confirmed, blocking) in `movement_map.html:1375,1557,1600,1636`. The legend cache tracks zoom level alone. With 165 visible mid-block crashes at 390 px, zoom from 15 to 14 and call toPrint(). All 165 marks return, but the printed key still says “Only intersections with 2 or more crashes are drawn here. Zoom in to see every crash.” Widening to 1000 px at the same zoom also leaves the stale key. Refresh the key when the calm state changes, including on entering and leaving print.
- ML-03 (confirmed, blocking) in `movement_map.html:933–936,962`. In the recorded-crashes overlay of a model view, makeOv() gives any group of two or more the ordinary fill and never adds the death dot. Two crashes at one location, one fatal, produced zero black markers in the overlay. Preserve the black indicator as the main crash layer does.
- ML-04 (confirmed regression, blocking) in `movement_map.html:548,1338–1342,1723`. A shared English link with ?pattern=Turn opens in Finnish with no selection when the matching row has pk="Käännös". The toggle transfers a kind index in memory, but the URL contains only the translated label. Use a language-independent identifier in shared links and verify the selection survives opening in either language.
- All 398 selected tests passed, as did the reverse diff check. The resolved California template matched the resolved base. I used the snapshot's synthetic fixtures and Node browser harness for the additional checks and did not repeat the live city builds.
- Verdict: changes required

## Handoff, round 2

- Tree: `7823be0dc8ce65f1ea60b15e451a8d5c5ee2971e`
- All four findings were confirmed and fixed:
  - ML-01: `words.Data` now translates warnings, street changes (`event`), changed corners
    (`changed`), street notes (`sn`) and the kind in `KINDS`. A sentence the place has its own
    words for is used as given; any other text without a translation stops the build. The month
    of a street change comes from the language's months. Street names and web addresses are kept.
    Test: `test_what_else_the_page_is_given_is_translated_or_stops_the_build`.
  - ML-02: the key is drawn again whenever the calm state changes, so on paper, back from it and
    at a new width. Test: the added part of `test_a_phone_draws_fewer_marks_zoomed_out` (fails
    without the fix).
  - ML-03: the recorded crashes under a model's view have the black dot where one of several
    crashes was a death. Same test (fails without the fix).
  - ML-04: an address holds the kind's English word (`KINDKEYS`) in every language; the toggle
    uses it too, and its index in memory is gone.
    Test: `test_a_picked_kind_has_the_same_address_in_every_language`.
- Also: `tests/test_report.py` had a test on the raw template; it reads California's version now.
- Verification on this tree: `make lint` and `make typecheck` pass; `test_map_languages`,
  `test_other_place`, `test_map_terms`, `test_movement_page`, `test_movement_diagram`,
  `test_report`, `test_crash_timeline`, `test_timeline_events`, `test_report_ranking` and
  `test_route_popups` pass. The template resolved for California equals main's. The 22 cities and
  the full `make check` are run again before the commit.

## Verdict, map-languages-1, round 2

- Tree: 7823be0dc8ce65f1ea60b15e451a8d5c5ee2971e
- ML-01 through ML-03 verified fixed. Finnish warnings, event labels and months rendered correctly. Printing showed all 165 marks with the updated key, and the grouped overlay showed one black dot for the fatal location.
- ML-04 (confirmed, still blocking) in `report/words.py:290–295` and `report/movement_map.html:548,1339,1724`. The original one-to-one example passes. With 164 rows labelled "Turn" and one labelled "Bend", both translated to "Käännös", opening `?pattern=Turn` highlights 164 crashes in English but 165 in Finnish. The Finnish page then writes `pattern=Bend` because indexOf returns the first matching translation. Switching back changes the selection to the single Bend crash. Keep the original kind as the grouping and selection key and translate only the display label, or reject ambiguous kind translations at build time. Add a two-key regression.
- All 400 selected tests passed. The staged diff passed the reverse application check and the resolved California template matched the base. Additional probes used synthetic inputs in the Node harness. I did not repeat the city builds or browser checks.
- Verdict: changes required

## Handoff, round 3

- Tree: `ba03dde5e18c95ced353cddfd904d41c9108edf2`
- ML-04: confirmed and fixed the second way offered: `words.Data.each` refuses two kinds of crash
  with one word in a language, and names both. With each word its own, `KINDWORDS` and
  `KINDKEYS` are one to one. Test: `test_two_kinds_of_crash_may_not_share_a_word`.
- New since round 2, asked for meanwhile: the word "source" of a street change's link is
  translated (`short.json`, `fi.json`), and two Finnish phrases beside it are reworded. The test
  of ML-01 covers it.
- Verification on this tree: `make lint` and `make typecheck` pass, and so do the ten test files
  named in round 2 (616 tests). The template resolved for California equals main's. The 22 cities
  and the full `make check` are run again before the commit.

## Verdict, map-languages-1, round 3

- Tree: ba03dde5e18c95ced353cddfd904d41c9108edf2
- ML-04 verified fixed. I repeated the 164 Turn and one Bend case with both translated to Käännös. The build now rejects the collision and names both kinds. The distinct-label shared-link test and Finnish timeline source-link test passed.
- All 616 tests in the ten named files passed. The staged diff passed the reverse application check. The resolved California template matched the base byte for byte. I did not repeat city builds or browser checks.
- No open findings.
- Verdict: accepted
