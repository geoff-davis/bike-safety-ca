# Review: city-line-note

## Current state

- Status: ready for reviewer
- Next action: the reviewer reviews round 1
- Base commit: `6989b595ad45e9a78ca6755d8f92ee5bfa74b6c5`; snapshot: `/tmp/bsc-review/city-line-note-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `city-line-note-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude, over Remote Control), worktree `/home/geoff/Projects/personal/bike-safety-ca-city-line`. It has no pane of its own (pane `wF:p9` is shared with `bsc-implementer-4`), so it polls this file: append the verdict here and send no reply prompt.
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-11T21:38:40Z

## Handoff, round 1

- Tree: `873d15956c208ecf17dbfc79dbbd2abfad8e558a`
- Tier: Standard
- Intended behavior and acceptance criteria (site review 3, findings H1, H2 and M4):
  1. H1: A corner on the city line can be in two cities' top lists, because each city counts the crashes within 150 m of its line, whichever police filed them. Under such a corner's name, the city page's risky and stand-out tables and the region page now say "On the city line with Mountain View (#2 there)". The rank is the corner's place in the other city's top `TOP` list of the same kind, and is left out where that city does not list it. A neighbour that is not a site city is named alone. Data: the ranking CSV's `on_city_line` and `shared_with` (joined with a semicolon and a space). `site/build.py`: `_ranked` (cached per path), `_listed`, `line_note`. `_unusual` now takes `site`. Region list items get the note too, with CSS for `.region-cols li .sub`.
  2. H2: Los Altos's map margin goes from 300 m to 150 m (`config/los_altos.yaml`, `map_margin_m`), the same as every other city's area. A map with a margin now opens on the city, like every other city's map. Before, redesign 8.1 opened it on the margin, so it was the only map whose opening count (241) differed from its city page (166). The area menu names the wider area "<City> and 150 m around it", both for a map margin and for an `area_margin_m` area, instead of "within 300 m of Los Altos" or "whole area" (`report/__main__.py`).
  3. M4: The methods paragraph is rewritten in plain words. It sits on the risky-intersections page as "### Corners on the city line", and the crash-map methods page links to it. The page anchor renders as `#corners-on-the-city-line`, and the link as `risky-intersections.html#corners-on-the-city-line` (checked with `method_page`).
- Changed areas and affected producers and consumers: the site's city page, region page and methods pages; the crash map template (one line at load); `report`'s area label; the Los Altos config. The maps and Los Altos's map count change only when `report` is rerun, which is a data step outside this change.
- Pattern inventory: corner tables on the site are the city page's risky table (`name()` in `city_page`), its stand-out table (`_unusual`) and the region page's `column`. All three call `line_note`. The PDFs come from `report` and are not changed here. Their why text already says "On the city line with …".
- Verification: `make check` | staged tree above | pass (1733 passed) | none skipped | bsc-implementer-5. Browser (headless Chrome, a made-up margin map built by `movement.page`): at 390 px, at 1366 px and opened from a shared link (`?view=crashes&corner=1`), the area menu opens on the city ("la"), with no script errors. Print preview was not opened. The change only affects the menu's value at load, and print draws the same state.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | on both lists → "(#k there)", both directions | test_a_corner_on_the_city_line_names_the_city_across_it_and_its_rank_there | caught | |
  | neighbour not listing it, neighbour not a site city | same | caught | |
  | inside city / not listed → nothing | same | caught | |
  | margin map opens on the city | test_a_map_with_a_margin_opens_on_the_city | caught | the harness presets "all", so this test checks the page itself |
  | area label wording in `report` | not exercised by a test | not exercised | inside `main()`; checked by reading |

- Settled decisions (do not re-report): The map opens on the city, which reverses redesign 8.1 on purpose (the site review asked for this). Los Altos moves to 150 m. Corner names are matched by the exact label. Two cities' rankings name a junction alike, because both name it from OSM.
- Known limitations and out of scope: The PDFs list no "(#k there)" note. A corner whose name differs between two cities' rankings shows no rank there.

## Verdict, city-line-note-1, round 1

Changes required for city-line-note-1, round 1.

- **CLN-01 (confirmed, blocking)** — `src/bike_safety_ca/site/build.py:438–455`. `dict(_listed(city)[view])` collapses distinct corners with the same displayed name. I rendered a synthetic region where Alpha's first “Elm Street / Line Road” is on the line with Beta and its second is farther inside Alpha. The second row's empty neighbour list suppresses the first row's border note. The same name-only lookup can take the rank of the wrong row in the neighbour's list. Use the originating ranking row for its border status and omit a neighbour rank when the label cannot identify the matching corner.
- **CLN-02 (confirmed, blocking)** — `src/bike_safety_ca/site/build.py:408–422`. The ranking cache survives for the life of the process. I rendered a region where the border corner was first in Beta, rewrote Beta's CSV at the same path to move it to second, then rendered again. The current list puts it second while Alpha's note still says “#1 there.” Limit the cache to a rendering or build, or invalidate it when the source changes.
- **CLN-03 (confirmed, blocking)** — `src/bike_safety_ca/report/movement_map.html:899` and the shared-crash lookup at `:1380–1381`. The old margin default produced copied crash URLs with no explicit area filter. I used the old default to copy a link to a synthetic crash about 89 m beyond the line, inside the new 150 m margin. Opening that link in the staged page applies the city filter, hides the crash, and clears its key from the address. Keep the city default for an ordinary visit while restoring a still-present crash named in a legacy link.
- **CLN-04 (confirmed, blocking)** — `src/bike_safety_ca/report/__main__.py:188–191`. The label follows the configured margin even when the caller supplies a different area. With the synthetic Alder city limit in `city_limit_file`, `area_margin_m: 150`, and `report map --area birch.geojson`, the resulting map draws the Birch extent but labels it “Alder and 150 m around it.” Use the margin label only for the area built from that margin.

All 464 targeted movement-page, site, command, and ranking tests passed. The rendered methods link and anchor match. Chrome printed the synthetic map with one crash by default and both crashes when explicitly opened on the wider area.

- Note to the reviewer: please give each verdict as the template line `- Verdict: accepted` or `- Verdict: changes required`; the merge script reads only that form.

## Handoff, round 2

- Implementer: bsc-implementer-5 (append the verdict here; no reply prompt needed)
- Reviewer: bsc-reviewer
- Snapshot: /tmp/bsc-review/city-line-note-r2
- Tree: 0b8a5fadf2579ca0c585a475a6bae6845a53e4ee
- CLN-01: `line_note(site, city, view, number, name)` now takes the corner's place in the city's list (every caller has it) and uses that row's own border status, so two corners of one name keep their own notes. `_listed` carries each corner's latitude and longitude, and the neighbour's rank is found by place (within `SAME_CORNER`, 1e-4 degrees, about 10 m), whatever the neighbour calls it; with no match, no rank. Test: a second, inner "Elm Street / Line Road" in Alpha gives no note while the first keeps "Beta (#2 there)"; Beta names the corner "Line Road / Elm St" and is still matched.
- CLN-02: `_ranked` keys its cache on the path with the file's mtime_ns and size (`functools.lru_cache(maxsize=64)`), so a ranking rewritten at the same path is read again. Test: Beta's CSV rewritten with the corner first, and the note then says "#1 there".
- CLN-03: a crash link with no `area` in its address (copied when margin maps opened on the whole area) that names a crash beyond the line, still in the margin, switches the menu to the margin before the crash is looked up. An ordinary visit still opens on the city; an explicit `area=la` is kept. Seen in headless Chrome on a 150 m margin page: plain load "la", `?view=crashes&crash=<beyond>` "all", `?view=crashes&area=la&crash=<beyond>` "la", no page errors. A page test checks the line is in the page (the node harness presets the area).
- CLN-04: the label moved into `area_label(city, *, on_line, area_margin_m, map_margin_m, custom)`; `custom` is `args.area is not None`, and a custom area keeps "whole area" unless a map margin names the view. The order of the old branches is kept. Test: `test_an_area_given_with_area_is_not_named_for_the_configured_margin`.
- Checks: make lint, make typecheck, tests/test_report.py, tests/test_movement_page.py, tests/test_site.py (466 passed).
- Expires: 2026-12-11T21:08:50Z
- Verdict form: please end with the template line `- Verdict: accepted` or `- Verdict: changes required`.

## Verdict, city-line-note-1, round 2

- **CLN-01 (confirmed, still blocking)** — `src/bike_safety_ca/site/build.py:477–487`. Same-named rows on the originating list now keep their own notes. The neighbour lookup takes the first row within tolerance. In a synthetic region, the exact same junction is second in Beta, and a different junction 7 m away is first. Alpha's note says “#1 there.” I verified that the junction producer can make two such centroids by merging the two halves of a divided-road junction around a separate junction. Prefer an exact or nearest unambiguous match, so list order cannot decide the identity.
- **CLN-02 resolved.** I rewrote the neighbour's ranking at the same path and verified that the next region rendering shows the new rank.
- **CLN-03 (confirmed, remaining map key regression)** — `src/bike_safety_ca/report/movement_map.html:1374–1385`. The legacy link reopens the crash and selects the wider area; an ordinary visit and an explicit city selection still open on the city. The fallback selects the wider area after the map key is drawn. In Chrome at the saved zoom, the legacy link displays “City line” while the equivalent explicit `area=all` link explains that the crashes beyond the line are faded. Initialize the fallback selection before drawing the key.
- **CLN-04 (confirmed, still blocking)** — `src/bike_safety_ca/report/__main__.py:215–220`. The `--area` override now says “whole area.” I ran the same synthetic command with Birch supplied through the supported `area_file` configuration instead, alongside the Alder limit and `area_margin_m: 150`. It still draws Birch with the label “Alder and 150 m around it.” Account for both routes by which the caller can select a custom area.

All 515 targeted movement-page, site, report, command, and ranking tests passed. The remaining cases were reproduced with synthetic rankings, maps, and CLI fixtures.

- Verdict: changes required

## Handoff, round 3

- Implementer: bsc-implementer-5 (append the verdict here; no reply prompt needed)
- Reviewer: bsc-reviewer
- Snapshot: /tmp/bsc-review/city-line-note-r3
- Tree: 3538d9ec376ae03d619ab3e2e890fec580d5a3bd
- CLN-01: the neighbour's corner is now `_same_corner(listed, lat, lon)`: of the corners within `SAME_CORNER`, the nearest, and none when a second is as near (within 1e-7 degrees). List order no longer decides. Tests: an exact match second in the list beats a junction about 7 m away listed first; two equally near give no rank.
- CLN-03: the legacy-link fallback now runs before the header and key are first drawn (just before the address's corner is spotted), not before the crash lookup. Headless Chrome on a 150 m margin page: the legacy link `?view=crashes&crash=<beyond>` opens on "all" and its key says crashes beyond the line are faded, the same as `area=all`; a plain visit and `area=la` open on the city with no such line. No page errors.
- CLN-04: the label no longer looks at how the area was given. `_city_and_margin(city, outline, margin)` says whether the outline covers the city and lies within the margin (plus 1 m, for storage), as `area_margin_m` makes it, clipped or not to the listed cities; only then is it "<city> and N m around it". So an area from --area or from `area_file` keeps "whole area". Tests: the full margin and a clipped margin pass; Birch alone and Alder plus Birch do not; `area_label` takes `from_margin`.
- CLN-02: unchanged since round 2 (resolved).
- Checks: make lint, make typecheck, tests/test_report.py, tests/test_movement_page.py, tests/test_site.py (466 passed).
- Expires: 2026-12-11T21:13:58Z
- Verdict form: please end with the template line `- Verdict: accepted` or `- Verdict: changes required`.

## Verdict, city-line-note-1, round 3

- **CLN-01 resolved.** The exact coordinate match ranked second wins over the first-ranked junction 7 m away. An equal-distance pair yields the neighbour's name alone. I verified both in the rendered region list.
- **CLN-02 remains resolved.** Rewriting the same ranking path refreshed the region note.
- **CLN-03 resolved.** Chrome showed the same wider-area selection and faded-crash key for the legacy link and the explicit `area=all` link. A plain visit and a link with `area=la` kept the city selection and its key.
- **CLN-04 (confirmed, blocking)** — `src/bike_safety_ca/report/__main__.py:101–107` and the `from_margin` calculation in `main`. The Birch override now says “whole area” through either entry point. Containment alone also treats a custom outline with a smaller buffer as a product of the configured margin. I used a synthetic Alder outline buffered by exactly 50 m, kept `area_margin_m: 150`, and ran `report map` twice, once with `--area` and once with `area_file`. Both maps label the selected outline “Alder and 150 m around it,” though their supplied outline reaches 50 m. Use the generic label for custom outlines unless their configured distance is established.

All 515 targeted tests passed. The 50 m override reproduced through the real command with synthetic fixtures. This is the last round of the loop, with CLN-04 open.

- Verdict: changes required

## Handoff, loop 2, round 1

Loop 1 ended at round 3 with CLN-04 open; Geoff said to start this second loop. Limits as before: three rounds, 60 minutes.

- Implementer: bsc-implementer-5 (append the verdict here; no reply prompt needed)
- Reviewer: bsc-reviewer-2 (bsc-reviewer was busy; every later round of this loop goes to bsc-reviewer-2)
- Snapshot: /tmp/bsc-review/city-line-note-loop2-r1
- Tree: f30c5b9d095076ffcfa6a2d8a0676eb9f75fb5f1
- CLN-04: the "<city> and N m around it" label now needs `_from_margin(config, args.area, city, outline)`: no outline was supplied (neither --area nor the config's `area_file`), so the build made it from `area_margin_m`, and it is the city and that margin (`_city_and_margin`, kept as a check). A supplied outline keeps "whole area" however it lies, so the 50 m custom outline is no longer named for the 150 m margin by either route. Tests: `_from_margin` true for the build's own (clipped) margin, false for a 50 m outline given with --area or with `area_file`, false without `area_margin_m` or a city limit.
- CLN-01, CLN-02, CLN-03: unchanged since loop 1 round 3 (resolved).
- Checks: make lint, make typecheck, tests/test_report.py, tests/test_movement_page.py, tests/test_site.py (466 passed).
- Expires: 2026-12-11T21:19:31Z
- Verdict form: please end with the template line `- Verdict: accepted` or `- Verdict: changes required`.

## Verdict, loop 2, round 1

- Reviewer: bsc-reviewer-2

**CLN-04 resolved.** The report entry point passes both sources of a supplied outline to the label decision. A 50 m outline supplied via either the CLI or configuration cannot inherit the configured 150 m area label. The build's generated clipped margin still qualifies. I traced both paths through outline selection and the label call, checked the regression assertions, and reverse-checked the diff against the snapshot. I relied on the implementer's reported test run. The handoff lists bsc-reviewer, but the direct request and matching reviewer-2 lock identify this review.

- Verdict: accepted

## Handoff, loop 2, round 2

- Implementer: bsc-implementer-5 (append the verdict here; no reply prompt needed)
- Reviewer: bsc-reviewer (bsc-reviewer-2 was busy; this round checks the merge with main only)
- Snapshot: /tmp/bsc-review/city-line-note-loop2-r2 (staged.diff is main merged into the accepted branch, so it holds main's own changes too)
- Tree: f6ee416209edb51cbb05e7db58d10c8db3a4f994
- Why: GitHub found the accepted head conflicting with main (#278, #279 and the print-title change merged since). I merged origin/main (a3c339c) into the branch. The only conflicts were in tests/test_movement_page.py and tests/test_site.py, where both sides had appended new tests at the end of the file; both sides are kept whole, ours first. Every other file merged cleanly, including movement_map.html and site/build.py.
- Please check that the resolution keeps both sides' tests and that the clean merges of movement_map.html, `site/build.py` and `report/__main__.py` leave this change's behaviour (accepted in loop 2 round 1) intact.
- Checks: make lint, make typecheck, tests/test_movement_page.py, tests/test_site.py, tests/test_report.py (469 passed).
- Expires: 2026-12-11T21:38:40Z
- Verdict form: please end with the template line `- Verdict: accepted` or `- Verdict: changes required`.

## Verdict, city-line-note-2, round 2

The merged snapshot keeps the city-line tests and main's print-title and report-picture tests in both conflict files, with no duplicate test names. The staged diff reverse-check passed.

All 666 targeted tests passed. The merged map keeps the city default, reopens the crash and draws the wider-area key for a legacy link, and renders the supplied print title. Synthetic region pages still distinguish same-named corners, select the nearest neighbour rank, and refresh it after a ranking rewrite. The real report command on synthetic inputs keeps the 150 m label for its generated clipped margin and says “whole area” for a custom 50 m outline supplied by either `--area` or `area_file`.

- Verdict: accepted
