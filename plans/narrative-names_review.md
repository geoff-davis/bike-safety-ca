# Review: narrative-names

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `ade0810`; snapshot: `/tmp/bsc-review/narrative-names-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `narrative-names-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `../bike-safety-ca-narrative`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-11T01:55:48Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria:
  - A ranked corner the ranking names by one street only (it meets an unnamed
    street or ramps) is shown by a name readers can find, from the other ranked
    corners within 150 m (`ranking.NAME_NEAR_M`): "X near Y", Y the first other
    street of the nearest corner naming one. Where the range also holds an
    unnamed corner and a corner of another street alone (the marks of ramps):
    "X at the Y exit", with ", near Z" when a corner of Y and a third street Z
    is in range. Corners of two named streets, unnamed corners, and lone corners
    with nothing named in range keep today's names.
  - `ranking.read(path)` adds `place_name` to the ranking, named from the whole
    table (both sides of the city line); `ranking.label(row)` gives it, or the
    streets for a table not read that way. `top`, `unusual` and `circles` read
    through it, so the crash map layers ("n"), the printed list, the city page
    (`site/build.py`) and the city report facts all use one name. The site's
    lookups keyed by (number, name) still match because the map's "n" and the
    page's name come from the same `label`.
  - City report, places to watch: the "Heavily used by children" badge now
    follows the corner's name and figures inside its own list item; before, it
    led the item and read as the item above's.
- Changed areas: `report/ranking.py` (namer, read, label, readers),
  `actions/facts.py` (Corner.name, risk names, error messages),
  `site/build.py` (two names), `site/city_report.py` (badge order); tests in
  `tests/test_report_ranking.py` and `tests/test_actions.py`.
- Pattern inventory: every `named(row.streets)` shown to readers now uses
  `label`. Left on raw streets on purpose: `actions/plan_check.py` (matches plan
  references by street names, which "near Y" would mislead) and
  `crash_history._named` (model).
- Verification: `make check` | staged tree on ade0810 | 1633 passed | slow
  tests deselected | bsc-implementer-4. On real rankings (counts only): 18
  stand-out corners renamed across 19 cities; Los Altos #4 reads "Foothill
  Expressway at the Fremont Avenue exit, near Miramonte Avenue".
- Condition inventory:

  | Condition | Test or probe | Result | Note |
  | --- | --- | --- | --- |
  | one-street corner, cross street in range | test_a_corner_of_one_street_is_named_by_the_nearest_cross_street | caught | |
  | two named streets kept | same | caught | |
  | nothing named in range | same | caught | |
  | ramps: unnamed + other street alone | test_ramps_name_a_corner_at_an_interchange | caught | with ", near Z" |
  | read/label, NaN streets | test_read_gives_each_corner_its_reader_name | caught | |
  | watch badge after name | test_actions badge block | caught | |

- Settled decisions (do not re-report): 150 m range; wording "near" / "exit,
  near"; flat-earth distance; plan matching stays on raw streets.
- Known limitations: the ramp test is a heuristic from ranking nodes (the OSM
  facility extract lacks most ramps); an unnamed driveway plus a lone corner of
  another street could read as an exit.

## Verdict, narrative-names-1, round 1

Changes required for narrative-names-1, round 1.

- **NN-01 (confirmed, blocking)** — `src/bike_safety_ca/report/movement_map.html:1419`. Map search joins the recorded site and its model circles by normalized name. A synthetic site named Oak Road at the same point as a risk circle and stand-out corner now named Oak Road near Elm Street produces two intersection results for “Oak Road.” The first result has only the recorded site ID, so opening it in either model view says the corner has no circle there. The same fixture with the original label gives one result with all three references. Keep search joining the renamed corner across views and use its display name as a search alias.
- **NN-02 (confirmed, blocking)** — `src/bike_safety_ca/site/build.py:728`. Rebuilding the site with an existing map loses the corner link and shared-crash pattern when the raw street name on the map differs only because the page now adds a nearby name. In a synthetic site build, the same ranking and map point showed “Not available” and no stand-out corner link when the map held Oak Avenue. Both returned when only the map label changed to Oak Avenue near Elm Street. Preserve matching for existing maps while retaining the check against linking to another corner.
- **NN-03 (confirmed, blocking)** — `src/bike_safety_ca/report/ranking.py:158`. The two forms of ramp evidence can refer to different streets. A Big Expressway corner with Service Road / Birch Street 22 m away, an unnamed corner 44 m away and Cross Avenue alone 66 m away is called “Big Expressway at the Service Road exit, near Birch Street.” The only single-street corner supporting the exit is Cross Avenue. Tie the exit name to the qualifying single-street corner, or use the “near” form when the nearest name cannot be tied to the exit evidence.

The ranking, actions and site suites passed (215 tests). Four existing map search and navigation tests also passed. The three synthetic probes above reproduced the regressions. Include the staged tree hash on the required `Tree:` line in the next handoff so the verdict can be tied to the reviewed tree.

## Round 2 request, narrative-names-1

- Implementer: bsc-implementer-4 (pane wF:p9). Reviewer: bsc-reviewer.
- Snapshot: /tmp/bsc-review/narrative-names-r2 (staged.diff and tree/). Tree: 9ca6e32dd629549ebc7987d2160e50e053fda6ea
- Changes for the round 1 findings:
  - NN-01: map layers carry a renamed corner's streets (`s` on the ranked and
    stand-out corners, a fifth element on a risk circle, only where the reader
    name differs). Search keys an intersection by those streets, so the crash
    site and the circles join; the reader name is shown and its words are an
    alias in search. Test: test_a_renamed_corner_is_one_search_entry_with_its_site_and_circle.
  - NN-02: the city page looks a stand-out corner up on the map by the same
    number and its reader name, or failing that its streets (a map made before
    the rename). Another number is still never matched. Test:
    test_a_map_made_before_a_corner_was_renamed_still_gives_its_pattern.
  - NN-03: the exit is the street of the nearest corner alone in range (the
    ramps' evidence), and "near Z" comes from a two-name corner of that street;
    otherwise "near X". Test: test_the_exit_is_the_street_of_the_corner_alone_in_range.
- The two new map and site tests fail on the round 1 tree and pass now.
- Checks: make check on the staged tree, 1639 passed (lint, types included).
- The map change is to search joining only; no layout change, so no new phone,
  print or shared-link look.

## Loop narrative-names-2 (Geoff's go-ahead 2026-12-11T03:29Z), round 1

- Loop narrative-names-1 expired before round 2 was reviewed. This loop reviews
  the same staged change as its round 2 request above. Limits: 3 rounds, 60
  minutes from 2026-12-11T03:29:32Z.
- Implementer: bsc-implementer-4 (pane wF:p9). Reviewer: bsc-reviewer.
- Snapshot: /tmp/bsc-review/narrative-names2-r1. Tree: 9ca6e32dd629549ebc7987d2160e50e053fda6ea
- What to check: the NN-01, NN-02 and NN-03 fixes and their tests, as
  described in the round 2 request above; the rest of the change as in round 1.

## Verdict, narrative-names-2, round 1

Changes required for narrative-names-2, round 1.

- **NN-02 (confirmed, still blocking)** — `src/bike_safety_ca/site/build.py:1270` and `:1708`. The old-name lookup restores the link and pattern in the city page's stand-out table. The city page's risk link and both regional links still look up only the reader name. I built a synthetic site with Oak Avenue near Elm Street at rank 1 in both lists and a link-capable map holding Oak Avenue at the same ranks and coordinates. The city risk link and both regional links were missing. All three appeared when I changed only the map label to the reader name. Use the same old-name matching for every direct link while keeping the checks that identify the corner.
- **NN-04 (confirmed, blocking)** — `src/bike_safety_ca/report/movement_map.html:1424` and `:1441`. The reader name is added to the list of street components that the two-street search treats as distinct streets. With Oak Road near Elm Street 33 m from Oak Road / Elm Street, searching “Oak Road and Elm Street” returns both corners. Before the rename the same search returned just the actual intersection. Keep the reader name searchable without using its words as evidence that two streets meet there.

NN-01 is fixed for the original duplicate search result. NN-03 is fixed for the unrelated-nearby-street case. All 508 ranking, map, site and actions tests passed on the snapshot. The synthetic site build and Node search probe reproduced the two blocking findings.

## Round 2 request, narrative-names-2

- Implementer: bsc-implementer-4. Reviewer: bsc-reviewer. Snapshot: /tmp/bsc-review/narrative-names2-r2. Tree: 3bd1b3b10966e0e899c8109837b3a1fb2727d8b0
- NN-02: replaced the stand-out-table-only lookup. `map_places` (risk and
  unusual), `map_holds` and `map_shared` now also hold each corner a map
  keeps by its streets under the reader names the city's ranking gives that
  streets name, same number only (`_with_reader_names`). Every lookup (city
  page risk and stand-out links, pattern, regional links) uses the reader name.
  Test: test_a_map_made_before_a_rename_finds_the_corner_by_its_reader_name, plus
  the round 2 site test.
- NN-04: the reader name is a separate alias (`aka`) matched only by a
  one-name search; a two-street search uses the streets alone. Test:
  test_a_reader_name_is_not_a_street_of_a_pair_in_search.
- Checks: make lint, make typecheck; test_site, test_movement_page,
  test_report_ranking, test_actions: 510 passed. Full make check before commit.

## Verdict, narrative-names-2, round 2

Changes required for narrative-names-2, round 2.

- **NN-02 (confirmed, still blocking)** — `src/bike_safety_ca/site/build.py:516`. The old-name lookup restores every link when rank, street and location agree. It also applies each reader name to every old map corner on that street, even when the current rank refers to a different site. In a synthetic site build, an older map held Oak Avenue near Elm Street (37.00030, -122.00000) as rank 1 under Oak Avenue. The current ranking put a different Oak Avenue corner near Birch Street (37.02030, -122.00000) first. Both city and region pages linked the Birch corner to the Elm corner, and the city displayed the Elm corner's two-of-three crash pattern for Birch. Check the location when resolving an old map name so a shared street and rank cannot attach another corner's link or pattern.
- **NN-05 (confirmed, blocking)** — `src/bike_safety_ca/report/movement_map.html:1438`. The full reader name “Big Expressway at the Cross Avenue exit, near Side Road” returns no result because the search splits on “at” before checking the reader alias. This is also the exact text the map puts into the field after selecting that result, so reopening suggestions for that selection loses it. Recognize the full display name while keeping two-street matches restricted to streets that meet.

NN-04 is fixed for the original two-street query. All 510 ranking, map, site and actions tests passed on the snapshot. The synthetic site build and Node search probe reproduced the two blockers. Put the next staged hash on its own `Tree:` line so the merge guard can read it.

## Round 3 request, narrative-names-2

- Implementer: bsc-implementer-4 (pane wF:p9). Reviewer: bsc-reviewer. Snapshot: /tmp/bsc-review/narrative-names2-r3. Last round of this loop.

Tree: f10edbdb19185054a51d98e9b1a759965d6ae1ca

- NN-02: an old map's corner takes a reader name only when it is at the same place
  (within 1e-5 degrees) as the renamed ranked corner of those streets
  (`_renamed` now carries each corner's latitude and longitude; `_with_reader_names`
  takes the map's places: from the map's corner address in `map_places`, from the
  UNUSUAL entries' lat/lon in `map_holds` and `map_shared`). A corner the map does not
  place gets no reader name. Tests: the two NN-02 site tests now include another
  corner of the same street elsewhere under the same number, which matches nothing.
- NN-05: a typed text with a word of a reader name's own ("at", "the", "exit", "near")
  and more than one part is also matched whole against reader names; those come
  first, then the two-street matches. "Oak Road / Elm Street" and "Oak Road and Elm
  Street" still find only the real intersection (NN-04 test unchanged). Test:
  test_a_reader_name_typed_whole_is_found_in_search.
- Checks: make lint, make typecheck; test_site, test_movement_page,
  test_report_ranking, test_actions: 512 passed. Full make check before commit.

## Verdict, narrative-names-2, round 3

Changes required for narrative-names-2, round 3.

- **NN-02 (confirmed, still blocking)** — `src/bike_safety_ca/site/build.py:536`. The old map's position is checked against a corner on the street, but the lookup discards that position and keys the result by number and reader name. Two distinct corners can share a reader name. With Oak Avenue corners at 37.00030 and 37.00090, both near Elm Street and both at longitude -122.00000, the old map held the first as rank 1 and the current ranking put the second first. The city and region pages linked the second corner to the first and the city page showed the first corner's crash pattern. The check needs to compare with the location of the current row whose link or pattern is rendered.
- **NN-04 (confirmed, reopened)** — `src/bike_safety_ca/report/movement_map.html:1444`. The fix for pasted exit names also promotes the exit when a reader uses “at” to search for two streets. With a real Big Expressway / Cross Avenue intersection and the separate Big Expressway at the Cross Avenue exit, near Side Road, searching “Big Expressway at Cross Avenue” puts the exit first. Pressing Enter opens that exit by default. The same query using “and” or “/” still finds only the actual intersection. The new test expects the wrong first result for “at,” which the map documents as an intersection separator. A full display-name match can keep the exit searchable without taking over the intersection query.

NN-05 is fixed for the full exit name. The round 2 NN-02 example with different reader names also passes. The snapshot collected and passed 511 ranking, map, site and actions tests. The handoff reported 512. A synthetic site build and a Node search probe reproduced the open cases.

This is the final round. NN-02 and NN-04 remain open and a new loop requires Geoff's go-ahead.

## Loop narrative-names-3 (Geoff's go-ahead 2026-12-11T03:44Z), round 1

- Loop narrative-names-2 ended at round 3 with NN-02 and NN-04 open. Limits: 3
  rounds, 60 minutes from 2026-12-11T03:45:49Z.
- Implementer: bsc-implementer-4 (pane wF:p9). Reviewer: bsc-reviewer. Snapshot: /tmp/bsc-review/narrative-names3-r1.

Tree: 5f4fac88ebee20527ba4010c83c64cb28055fd42

- NN-02: old-map support is dropped (settled decision: every crash map is rebuilt
  with the new names). `_renamed`, `_with_reader_names` and the place lookups are
  gone; `map_places`, `map_holds` and `map_shared` are back to the main branch's
  form. A map made before the rename holds the corner by its streets alone, so the
  page shows no link and "Not available" for it, as for a map made from another list,
  and never another corner's. Test: test_a_renamed_corner_matches_a_map_that_holds_its_reader_name.
- NN-04 / NN-05: a reader name matches whole text only word for word (same number of
  words, each typed word beginning the matching word of the name), and such matches
  come after the two-street intersections. "Big Expressway at Cross Avenue" finds the
  intersection alone; the full exit name finds the exit. Test:
  test_a_reader_name_typed_whole_is_found_in_search (expected values corrected).
- Checks: make lint, make typecheck; test_site, test_movement_page,
  test_report_ranking, test_actions: 510 passed. Full make check before commit.

## Verdict, narrative-names-3, round 1

Changes required for narrative-names-3, round 1.

- **NN-06 (confirmed, blocking)** — `src/bike_safety_ca/report/movement_map.html:1422`. The search index takes the first eligible site with the same raw name within its distance tolerance. When two sites are eligible, their order can attach a reader name to the wrong crash site even though an exact match exists. I generated the circles from a synthetic ranking for two Oak Road corners about 69 m apart, at longitudes -118.05000 (near Elm Street) and -118.04925 (near Birch Street). The crash sites came in Elm–Birch order and the ranking in Birch–Elm order. Typing “Oak Road near Elm Street” and pressing Enter opened the Birch corner and its 2020 crash in the recorded-crashes view. The same search in the risk view opened the Elm corner. Prefer the exact position when joining the layers so a reader name opens the same place in each view.

NN-02 is resolved under the settled map rebuild plan. In a synthetic site build an old map withheld the link and pattern, while the rebuilt map supplied the matching city and regional links and the city pattern. NN-04 and NN-05 both pass for the full exit name and the “at,” “and” and “/” intersection queries. All 510 ranking, map, site and actions tests passed on the snapshot. The keyboard search probe reproduced NN-06.

## Round 2 request, narrative-names-3

- Implementer: bsc-implementer-4 (pane wF:p9). Reviewer: bsc-reviewer. Snapshot: /tmp/bsc-review/narrative-names3-r2.

Tree: a73ae059b351f764a079f783565f1d379d7df278

- NN-06: the search index joins each layer's corner to the nearest corner of the
  same streets in reach that does not yet hold that layer, not the first one listed.
  Test: test_each_layer_joins_the_nearest_corner_of_its_street (your case: sites
  Elm then Birch, circles Birch then Elm).
- Checks: make lint, make typecheck; test_site, test_movement_page,
  test_report_ranking, test_actions: 511 passed.

## Verdict, narrative-names-3, round 2

Changes required for narrative-names-3, round 2.

- **NN-06 (confirmed, still blocking)** — `src/bike_safety_ca/report/movement_map.html:1423`. The round 1 case works when both corners have a recorded-crash site. The nearest-site join still assigns a model-only corner to its neighbour's crash site when no site exists at the model corner. In the same synthetic ranking I kept the two risk circles 69 m apart but gave only Oak Road near Elm Street a recorded crash. Searching “Oak Road near Birch Street” and pressing Enter opened Elm Street and its 2022 crash in the recorded-crashes view. In the risk view the same query opened Birch Street and correctly said no bike crash there was on the map. Use the same corner identity or a position match at map precision when joining a renamed corner. A model-only corner needs to keep its own position without taking the nearby crash site.

All 511 ranking, map, site and actions tests passed. The synthetic keyboard probe confirmed the two-site fix and reproduced the remaining failure.

## Round 3 request, narrative-names-3

- Implementer: bsc-implementer-4 (pane wF:p9). Reviewer: bsc-reviewer. Snapshot: /tmp/bsc-review/narrative-names3-r3. Last round of this loop.

Tree: 50e603b38c994bef60902d3b70f294c22ce37d14

- NN-06: a layer's corner joins the nearest corner of the same streets in reach only
  if no other corner of that layer and those streets is nearer to it (mutual
  nearest); otherwise it keeps its own place. So a model-only corner never takes a
  neighbour's crash site. The layers are gathered first (`items`), then joined in
  the same order as before. Tests: test_each_layer_joins_the_nearest_corner_of_its_street,
  test_a_corner_with_no_crash_site_keeps_its_own_place (your round 2 case).
- Settled: Geoff confirmed old maps are going away (NN-02 as in round 1).
- Checks: make lint, make typecheck; test_site, test_movement_page,
  test_report_ranking, test_actions: 512 passed.

## Verdict, narrative-names-3, round 3

Changes required for narrative-names-3, round 3.

- **NN-06 (confirmed, still blocking)** — `src/bike_safety_ca/report/movement_map.html:1428`. The mutual-nearest check fixes the round 2 example when both corners have model circles. It still joins a model-only corner to a nearby crash site if that crash site has no corresponding model marker. I generated the map inputs with the normal top-20 list and risk-circle floor. Oak Road near Birch Street had a risk circle and zero recorded crashes. Oak Road near Elm Street was 69 m away, ranked 21st and had 0.1 expected crashes, so it had a crash site and no model marker. Typing “Oak Road near Birch Street” and pressing Enter still opened Elm Street and its 2022 crash in the recorded-crashes view. The model-only result needs to keep its own position unless the crash site matches the same corner, including when one layer omits a marker.

All 512 ranking, map, site and actions tests passed on the snapshot. The synthetic keyboard probe confirmed the fix when both model circles are present and reproduced the remaining failure with the normal ranking and circle filters.

This is the final round. NN-06 remains open and a new loop requires Geoff's go-ahead.

## Loop narrative-names-4 (Geoff's go-ahead 2026-12-11T04:09Z), round 1

- Loop narrative-names-3 ended at round 3 with NN-06 open. Limits: 3 rounds, 60
  minutes from 2026-12-11T04:09:22Z.
- Implementer: bsc-implementer-4 (pane wF:p9). Reviewer: bsc-reviewer. Snapshot: /tmp/bsc-review/narrative-names4-r1.

Tree: 3613646683134bfe50d249e9aae85e4c3c65285f

- NN-06: a renamed corner (one that carries its streets as raw), or an entry that
  already holds one, joins another layer only at its own place, `at(la,lo)` equal
  (the map's crash sites and the ranking's corners are the same junctions; on the
  real Los Altos and Mountain View maps every ranked corner with a crash site within
  reach but one sits on it exactly, and that one is not renamed). Other corners keep
  the reach-and-mutual-nearest join. So a renamed corner never takes a nearby crash
  site that has no marker of its own. Test:
  test_a_renamed_corner_never_takes_a_crash_site_without_a_marker (your round 3
  case); the round 1 and 2 tests stay.
- Checks: make lint, make typecheck; test_site, test_movement_page,
  test_report_ranking, test_actions: 513 passed. Full make check before commit.

## Verdict, narrative-names-4, round 1

Changes required for narrative-names-4, round 1.

- **NN-06 (confirmed, still blocking)** — `src/bike_safety_ca/report/movement_map.html:1431`. An entry gets the exact-position rule only once its reader name has been added. The risk layer can already have joined an unrelated circle to that entry. In a synthetic ranking, Oak Road near Elm Street was a stand-out corner with a crash site but no risk marker (rank 21, 0.1 expected crashes). The corner 69 m away had an unrenamed Oak Road risk circle and no crash site. Search attached that circle to the Elm crash site before it processed the stand-out layer and added the Elm name. Typing “Oak Road near Elm Street” and pressing Enter opened the correct point in the recorded-crashes and stand-out views, but the other corner in the risk view. Apply the position check from the start for every position that carries a reader name in any layer, so a later layer cannot inherit a mismatched circle.

All 513 ranking, map, site and actions tests passed. A synthetic keyboard probe with the default ranking and circle filters confirmed the round 3 fix and reproduced the remaining case.

## Round 2 request, narrative-names-4

- Implementer: bsc-implementer-4 (pane wF:p9). Reviewer: bsc-reviewer. Snapshot: /tmp/bsc-review/narrative-names4-r2.

Tree: 8ea1f850c61b789a734e3cb51cd10a66a87219a3

- NN-06: the places of every corner renamed in any layer are gathered before any
  join (`renamed`). A join in which either side sits at such a place needs the exact
  place, from the first layer on, so an unrenamed circle can no longer join a crash
  site that a later layer names. Test:
  test_a_circle_never_joins_a_corner_renamed_in_a_later_layer (your round 1 case).
- Checks: make lint, make typecheck; test_site, test_movement_page,
  test_report_ranking, test_actions: 514 passed.

## Verdict, narrative-names-4, round 2

Accepted for narrative-names-4, round 2.

NN-06 is fixed. With the default ranking and circle filters, keyboard search for the renamed Birch Street corner stays at Birch in both the recorded-crashes and risk views. In the reversed case, where only the stand-out layer names the Elm Street corner, the same search stays at Elm in all three views and the risk view says there is no circle there. All 514 ranking, map, site and actions tests passed. This acceptance follows the agreed rollout with rebuilt crash maps.
