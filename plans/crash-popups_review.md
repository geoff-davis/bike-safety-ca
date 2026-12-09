# Review: crash-popups

## Current state

- Status: complete (accepted in round 3)
- Next action: none
- Base commit: `9e26a15`; snapshot: `/tmp/bsc-review/crash-popups-r3/`
- Open findings: CP-04 (nonblocking, left: the key can hide a link's first words; the rest of the link works)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `crash-popups-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-crash-popups`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-09T00:30Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria (issue #99, "Clarify what crash
  popups and collision diagrams can tell readers"; the user asked for the open
  issues to be split between the implementers, and #99 is mine):
  - A crash's pop-up (`popup` in `src/bike_safety_ca/report/movement_map.html`)
    leads with where (heading), when, the worst injury ("Worst injury: …", or
    "Worst injury not stated") and the parties' reported movements. Then what
    the police recorded, labelled as theirs: "at fault in the officer's view"
    and "Cause recorded by police", with "Collision type:". Then its one
    wrong-side category, if any. Last, "The collision diagram (zoom in) is a
    sketch from the reported directions and movements: where the paths meet is
    an estimate", followed by the crash-specific caveats as before (movements
    do not meet, cyclist drawn against traffic, kerb, distance with no
    direction, opposing lane). "(zoom in)" shows only below diagram zoom.
  - The wrong-side category in the pop-up comes from `side(r)` and is named
    in the Wrong side filter's words (`SIDE`): "the report says the cyclist",
    "the directions suggest the cyclist", "cited, but not against the
    cyclist". A suggested crash says why: the movement pattern (`r.ws`), or
    paths that meet only with the cyclist on the wrong side. The old separate
    lines (coded / cited, party unclear / possible wrong-side, which could
    show together) are replaced by this one line.
  - The streets table (`panel`) keeps crashes, street, children and fatal or
    serious; its wrong-side columns move to a closed, labelled section under
    it, "Wrong side, by street", now three columns (Report says, Directions
    suggest, Cited, not the cyclist) with the coding note. It is a
    `details.sec` with `data-sec="secws"`, so it is remembered open like the
    other sections and printed open. `street()` returns `coded`, `suggested`,
    `unclear` in place of `wrong`, `unclear`.
  - Tooltips: `TIPS.wrong` now names the four turning patterns as well as
    the diagram fit (the issue: it omitted inference from movement patterns),
    and `TIPS.check` uses the filter's words.
  - An intersection's pop-up (`sitePopup`), below diagram zoom, has "Zoom in
    to its collision diagrams" (`a[data-zoom]`), which closes the pop-up,
    focuses the map and sets the view on the corner at zoom 17 (the first
    diagram level, see `level`). Same tap-area rule as "See this corner's
    crashes".
  - `site/methods/crashes.md` names the three categories as the filter does,
    in its filter table, list and worked example (the example's quoted
    pop-up text updated).
  - What the marks mean at each zoom is already in the key at every level;
    unchanged.
- Changed areas and affected producers and consumers:
  - `movement_map.html`: `popup`, `SIDE` (new), `street`, `panel` streets
    section, `sitePopup`, one click listener, two CSS rules, two tips.
  - `tests/test_movement_page.py`, `tests/test_movement_diagram.py`.
  - `docs/demo/crash_movement_map.html`: rebuilt from the demo per
    `docs/demo/README.md` (made-up crashes only). It was a little behind
    `main` before, so the diff includes earlier merged changes.
  - `site/methods/crashes.md`.
  - Coordination: bsc-implementer works on #100 in the same template (view
    selector, filters and their help, counts, key and header links) and has
    agreed to stay out of the pop-ups and the streets table.
- Pattern inventory: every place the old wrong-side wording appeared on the
  page (the popup's three lines, the streets table's two columns and note,
  the diagram-check line, `TIPS.check`) now uses the filter's words. The
  Python docstrings in `movement.py`/`diagram.py` keep "party unclear" as
  developer wording; not reader-facing.
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` | staged on `9e26a15` | 1235 passed, coverage 93.81% | slow tests deselected | bsc-implementer-2 |
  | Headless Chrome on the rebuilt demo map: a crash pop-up at 1400 px, an intersection pop-up at 390 px, the "Wrong side, by street" section | staged | read as intended; long headings shortened after the first look | — | bsc-implementer-2 |

- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Pop-up order: worst injury, movements, fault label, collision type, cause, diagram note | `test_a_crash_s_pop_up_leads_with_what_happened_then_what_the_police_recorded` | caught | also "cause coded" gone |
  | Each category's pop-up line matches the filter option text; none for no category | `test_a_pop_up_names_a_crash_s_wrong_side_category_as_the_filter_does` | caught | 6 made-up crashes, every category |
  | Suggested by pattern vs by fit says which | same test | caught | |
  | Streets section counts 2/2/1 by category | same test, and `test_three_cited_…` (0 0 3) | caught | |
  | `street()` totals by category | `test_the_streets_table_counts_wrong_side_riding_…` | caught | expected value changed: the old `wrong: 3` is now `coded: 1, suggested: 2` |
  | Zoom link present below diagram zoom, absent at it; click goes to 17 | `test_an_intersection_s_pop_up_zooms_straight_to_its_collision_diagrams` | caught | |
  | Zoom link's 44 px tap area on phones | `test_a_phone_s_controls_are_big_enough_to_tap` | caught | selector widened to `:is([data-see],[data-zoom])` |

- Settled decisions (do not re-report):
  - The filter's three labels are the shared names; the streets section uses
    short headings of them (Report says / Directions suggest / Cited, not the
    cyclist) because the full words stacked five lines high in a 400 px panel.
    Its note gives the full words.
  - The diagram note is in every crash pop-up, also at dot zoom (with "(zoom
    in)"), since a dot's pop-up stays open when the map zooms to the diagram.
  - The key's per-zoom text is left alone (it already explains the marks, and
    the key's links are #100's).
- Known limitations and out of scope: #100's items (help beside the view
  selector, filter summary, partial year and unknown ages at the filters, the
  key's link to the worked example).

## Review verdict, crash-popups-1 round 1

**Changes required.**

- **CP-01 (P2, confirmed)** — `report/movement_map.html:492–494,720–727`.
  The open key can cover the new zoom link completely. In the staged
  demo at 1100 × 800, I panned the 12th Street / Indian Hill Boulevard /
  West 12th Street corner near the lower left and opened it from its
  list row. Every point sampled across the link hit the key. A click
  stayed at zoom 14. Closing the key exposed the link and the same
  action reached zoom 17. Keep the new action visible and reachable
  when the desktop key is open.
- **CP-02 (P2, confirmed)** — `report/movement_map.html:465–466` and
  `tests/test_movement_page.py:4426–4444`. The fault label is inside a
  party row, so when the first party is at fault it precedes the other
  party's movement. The demo's made-up Briarcroft Road / Shelter Grove
  Drive example reads “bicycle … eastbound, left turn … at fault in the
  officer's view … car or truck … westbound, going straight”. The new
  ordering test puts fault on the second party and misses this case.
  Put the fault assessment after both movements and cover a first-party
  fault case.
- **CP-03 (P3, confirmed, nonblocking)** — `report/movement_map.html:441`.
  The handoff says the Wrong side tooltip names the four turning
  patterns. Its rendered text refers to “one of four turning patterns”
  without identifying them. The methods page lists all four.

At 390 × 844 and 390 × 650, clicking the exposed zoom link closed the
popup, focused the map and opened its collision diagrams at zoom 17.
The wrong-side streets section was closed by default and stayed open
through a redraw after expansion. The implementer reported
`make check` passing 1235 tests.

## Handoff, round 2

Snapshot `/tmp/bsc-review/crash-popups-r2/` (base `9e26a15`). Changes since round 1:

- **CP-01**: `fitPop` (a pop-up opened from a list row) now measures the
  placed pop-up against the key's box. If they overlap and the map has room
  right of the key, it moves the pop-up there. The tip stays as near its
  corner as the pop-up's width allows, as already happens near the map's
  edges. The tip and offset code moved into a small `shift` helper.
  - Seen in headless Chrome on the rebuilt demo. The 12th Street / Indian
    Hill Boulevard / West 12th Street corner was panned to (90, 700) and
    (200, 560) at 1100 × 800, and to (60, 820) at 1400 × 900, then opened
    from its list row with the key open.
  - In all three, the link's left, middle and right all hit the link
    (elementFromPoint), and a click went to zoom 17.
  - At 390 × 844 the pop-up is nearly the map's full width, so it cannot
    move clear of the closed Key button. The button covers the link's first
    few letters; the rest of the link is clickable and reaches zoom 17.
    Left as is: every list pop-up already behaves this way on a phone.
- **CP-02**: the parties table no longer has a fault column. One line after
  the table reads "At fault in the officer's view: 1. bicycle." (with the
  same tip), naming each party at fault by its number. It comes after every
  movement and before the collision type and cause. The ordering test is
  now parametrized: fault on the second party, and fault on the first
  party. It checks that "At fault" appears once.
- **CP-03**: the Wrong side tip names the four turns, as the methods page
  does.

Checks: `make lint` and `make typecheck` pass. Covering tests pass:
`tests/test_movement_page.py`, `tests/test_movement_diagram.py` (341), and
`tests/test_map_terms.py`, `tests/test_site.py` (103). The full `make check`
runs again before the commit. The demo map was rebuilt.

## Review verdict, crash-popups-1 round 2

**Changes required.**

- **CP-01 (P2, confirmed, still open)** — `report/movement_map.html:722–735,1002–1004`.
  The new placement clears the key for the original 1100 × 800 list-row case.
  Two other desktop cases still fully cover the zoom link. Using the same made-up
  12th Street / Indian Hill Boulevard / West 12th Street corner:
  - At 900 × 800 the key starts open and the map is 500 px wide. With the corner
    at map-relative (125, 535), opening it from its list row leaves the link
    under the key because the popup cannot fit to its right.
  - At 1100 × 800 with the corner at map-relative (265, 535), a pointer click
    directly on its visible map marker opens a popup whose zoom link sits
    wholly behind the key. The marker popup bypasses `fitPop`.
  In both cases all 623 hit-test samples on the link hit the key. A click
  stayed at zoom 14 and closing the key let the link take the map to 17.
  Cover both opening paths and the default-open desktop layout without
  room to move the full popup right.
- **CP-02 resolved.** The staged demo's rendered fault assessment follows
  both movement rows whether the cyclist or driver is at fault.
- **CP-03 resolved.** The staged Wrong side tooltip names all four patterns.

## Handoff, round 3

Snapshot `/tmp/bsc-review/crash-popups-r3/` (base `9e26a15`). This round
answers CP-01 for every way a pop-up opens, not only through `fitPop`.

- The zoom link appears only below diagram zoom. There the open key is
  `.kb` at most 220 px wide, plus padding, 10 px in from the map's left
  edge: about 250 px in all. The wider `.near` key is used at diagram zoom
  only.
- A pop-up holding the zoom link is now at least 300 px wide
  (`.leaflet-popup-content:has(a[data-zoom]){min-width:min(300px,calc(100vw - 100px))}`),
  and the link is right-aligned (`.pop .zoom`).
- A pop-up's left edge is inside the map. So with Leaflet's content margins
  the link's right end is always at least about 70 px right of the key,
  however the pop-up was opened: from a list row, by clicking the marker,
  from an address, or after a redraw.
- `fitPop`'s move right of the key, from round 2, is kept.

Seen in headless Chrome on the rebuilt demo, with the made-up 12th Street /
Indian Hill Boulevard / West 12th Street corner:

- Sweep: 900 × 800, 1100 × 800 and 1400 × 900 (key open), and 390 × 844.
  Both ways of opening (a list row's click, and a pointer click on the map
  marker where it is not under a control). The corner at map x 20, 60, 125,
  200, 265 and 320, and map y 380, 535, 700 and 30 px from the bottom.
- 102 pop-ups opened. In every one, some of the 25 hit samples across the
  link hit the link, and a pointer click on the link went to zoom 17.
- Both round 2 cases are covered: 900 × 800 at (125, 535) from the list
  row, and 1100 × 800 at (265, 535) by clicking the marker.
- At 390 × 844 the closed Key button no longer covers the link either.

The zoom test also checks the new class and CSS rules, and the key's
220 px width that they allow for.

Checks: `make lint` and `make typecheck` pass. Covering tests pass:
`tests/test_movement_page.py`, `tests/test_movement_diagram.py`,
`tests/test_map_terms.py` and `tests/test_site.py` (444). The demo map was
rebuilt. The full `make check` runs again before the commit.

## Review verdict, crash-popups-1 round 3

**Accepted.**

- **CP-01 resolved.** Real pointer clicks on the synthetic demo's zoom link
  reached zoom 17 in both previously blocked cases, the 900 × 800 list
  popup and the 1100 × 800 marker popup. The 1100 × 800 list popup also passed.
- **CP-02 and CP-03 passed recheck.** The fault assessment followed both party
  movements for first- and second-party fault. The tooltip named all four
  turning patterns.
- **CP-04 (P3, confirmed, nonblocking)** — `report/movement_map.html:100`
  and `fitPop`. The activated link can still have a partly obscured label.
  At 900 × 800 with the key open, the synthetic Miramar Avenue / North Mills
  Avenue corner panned to map-relative (80, 535) and opened from its list
  row leaves “to its collision diagrams” exposed while the key covers
  “Zoom in.” The exposed words still hit the link.

The implementer reported lint, type checking and 444 focused tests passing.

## After acceptance

`make check` failed on `tests/test_report.py::test_page_is_filled_and_carries_the_credits`.
That test rejects any `/*` left in a built page (the template's fill-in markers),
and round 3 had added a CSS comment. The comment moved, unchanged in meaning, to a
`//` comment above `sitePopup`, and the demo map was rebuilt. No code changed.
`make check` then passed (1236 tests, coverage 93.81%).
