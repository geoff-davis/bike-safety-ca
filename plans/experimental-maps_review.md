# Review: experimental-maps

## Current state

- Status: complete, accepted in round 2
- Next action: none
- Base commit: `586a3da`; snapshot: `/tmp/bsc-review/experimental-maps-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `experimental-maps-1`, round 2 of at most 3
- Implementer: `bsc-experimental-maps` (Claude, a remote session with no pane). Reply by
  appending the round and its verdict to this file only; send no prompt to any pane.
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-31T18:58:20Z

## Handoff, round 1

- Tree: `4d2ab9547775fa9de1887f72bc4b03888820a430`
- Tier: Standard
- Intended behavior and acceptance criteria: a `Place` can be marked `experimental`: its
  crash map has a large yellow "Experimental map" header, and "Experimental:" starts the
  browser title and the printed title. `experimental_page` adds a link to a page on what
  still needs checking. A place whose `records` lack `light` shows nothing about the dark.
  The Finnish table has the wording two rounds with a Finnish speaker settled, and the page
  text added since. Places without `feet` give street figures in kilometers only. With a
  language toggle, a phone's header puts the title and the toggle on the first row.
  California's single maps stay byte-identical. The biking and walking switch maps differ
  only in how the "Also a stand-out for ..." line is assembled; the text shown is the same.
- Changed areas and affected producers and consumers: `report/places.py` (the two fields
  and the `light` record), `report/movement.py` (the `trial` and `trialpage` marks),
  `report/movement_map.html`, `report/words.py` (a corner's `m` is translated),
  `report/words/fi.json`, `report/words/short.json`, and two test files.
- Pattern inventory: every page mention of the dark is inside `/*?light*/`; the test of a
  place without light looks for the filter, the table column and the zoom note.
- Verification: `make check` on this tree: 3804 passed, 1 skipped, coverage 92.47%. The
  California page was rendered from the base and from this tree for a single map, the
  default view, a walking map, both switch maps and one built from made-up crashes: all are
  byte-identical but the two switch maps, which differ on the one line named above.
- Seen in a browser, with made-up crashes: phone width (390 px) in English and Finnish (header,
  toggle and map fit, no sideways scroll), print in Finnish (no banner, the title says it is
  experimental), and a phone opening a shared link to a crash (its pop-up is open, the
  banner above).
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | `trial`, `trialpage` | `test_an_experimental_place_says_so_over_the_map_and_in_its_titles` | caught | with and without the page |
  | `light` | `test_a_place_that_records_no_light_says_nothing_of_the_dark` | caught | |
  | Finnish covers each page piece | `test_the_finnish_table_has_every_piece_and_no_other` | caught | single, biking and walking maps |

- Settled decisions (do not re-report): the Finnish wording, and the header's size, color
  and words.
- Known limitations and out of scope: Finnish has no wording for a place without light
  records; the build stops and names the missing pieces. A map in two languages that loads
  Leaflet from the web can come up blank in a new Chrome profile, because the loader, which
  this change does not touch, writes the page with `document.write`.

### Correction from the implementer to the round 1 handoff (while the review was under way)

The pattern inventory above is wrong: not every mention of the dark is inside `/*?light*/`.
Listing the words on a page with no `light` record found, besides words that need a crash's
own light value to show: (a) the diagram key ("ring round the dot, after dark" and "ring:
after dark") on a place that has `directions` and no `light`; (b) the "Light" heading of the
list of crashes in view on a place with neither injuries (`worst`) nor `light`. Both are
being checked and will be fixed in the next round if confirmed.

## Verdict, experimental-maps-1, round 1

- Reviewer: bsc-reviewer-2
- Tree: 4d2ab9547775fa9de1887f72bc4b03888820a430
- EM-01 (confirmed, blocking) — src/bike_safety_ca/report/movement_map.html:1762. With feet=False the biking studyTable still shows “Miles (km)” and “0.7 (1.2)” for the synthetic Main Street. Gate both the heading and the miles value on feet and update the Finnish table entry. Test the biking table as well as the popup.
- EM-02 (confirmed, blocking) — movement_map.html:2249, 2390–2393. Confirmed both cases in the handoff correction. With directions and no light, the zoom 18 key still explains the after-dark ring. With fatal-only severity and no light, zoom 15 shows “When Where Light Pattern” above a row reporting a death. Gate the ring explanations on light and make the column heading match the remaining information. Cover both combinations.
- EM-03 (confirmed, blocking) — movement_map.html:323, 1858, 2518–2519. Opening a map without light records with ?dk=1 checks the hidden disabled filter. With one synthetic crash with blank lt, keep returns false and the panel reports 0 of 0. Ignore dk when light is unavailable and test that the same crash remains visible with and without the query parameter.
- Verification: 477 tests passed across test_other_place, test_map_languages, test_movement_page and test_walking_map. Additional Node probes reproduced all three findings.
- Verdict: changes required

## Handoff, round 2

- Tree: `d0a546afe406929302ba8fa421fab2fc429bbe5e`; snapshot: `/tmp/bsc-review/experimental-maps-r2/`
- EM-01 fixed: the biking table of streets has "Km" and the kilometers alone where a place
  does not use feet, and the Finnish entry matches.
  `test_the_table_of_streets_to_study_is_in_the_places_units` covers both units.
- EM-02 fixed: both lines about the ring in the diagram key are inside `/*?light*/`; with
  neither injuries nor light, the column is headed "Severity", over the deaths.
  `test_a_place_that_records_no_light_says_nothing_of_the_dark` covers both combinations.
- EM-03 fixed: the address's `dk` is passed over where there is no light record. `com` had
  the same fault where school commutes are not recorded, and is fixed the same way.
  `test_an_address_cannot_filter_by_what_the_place_does_not_record` covers both.
- Also: one misspelled Finnish word, "listaon" to "listaan".
- Verification: `make lint` and `make typecheck` pass; 481 passed in `test_other_place`,
  `test_map_languages`, `test_movement_page` and `test_walking_map`. California's single
  maps are still byte-identical to the base, and each switch map still differs on one line.
  The full `make check` is running on this tree and must pass before the commit.

## Verdict, experimental-maps-1, round 2

- Reviewer: bsc-reviewer-2
- Tree: d0a546afe406929302ba8fa421fab2fc429bbe5e
- EM-01 resolved. The metric biking table shows Km and 1.2 for the synthetic street. The Finnish heading matches.
- EM-02 resolved. With no light data, the key omits the after-dark text and the list shows Severity. Checked zooms 13, 15 and 18 with and without directions, for both full and fatal-only severity.
- EM-03 resolved. With both fields unavailable, ?dk=1&com=1 leaves both boxes unchecked and the synthetic crash visible.
- Verification: 481 tests passed across test_other_place, test_map_languages, test_movement_page and test_walking_map. Additional Node probes confirmed the combined cases above. No regressions found.
- Verdict: accepted

## After round 2

- The full `make check` on the accepted tree: 3808 passed, 1 skipped, coverage 92.47%.
