# Review: routes-08e

## Current state

- Status: complete (accepted in round 1)
- Next action: none
- Base commit: `51087ae`; snapshot: `/tmp/bsc-review/routes-08e-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `routes-08e-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-routes-08e`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-09T01:03Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria:
  - `site/cities.yaml` reads the walkbike-routes re-render `2026-12-08e`
    in place of `08c`. It covers the same 12 studies.
  - The site bar on a route map names the joint map as the map does. That
    name is the export's new `map_name` (docs/site-export.md in
    walkbike-routes: "the name the map at files.map calls itself … for a
    site's links and breadcrumbs", added within version 1), such as "All
    schools".
    - It is used in the breadcrumb, in a destination map's trail, and in
      the phone bar's back label.
    - An older export without the field keeps the site's own name ("Routes
      to all schools", or the study's name for one destination).
  - The site bar on every map page (route maps and the crash map) uses
    Public Sans, not the system font alone.
    - `add_bar` adds an `@font-face` for `<up>fonts/public-sans-latin.woff2`,
      which the build already copies, and `BAR_STYLE` uses `FONT_STACK`.
    - The map's own text is unchanged. A walkbike map asks for
      `/fonts/public-sans-latin.woff2` itself, and the site already serves
      that file.
- Changed areas: `src/bike_safety_ca/site/build.py` (the font comment,
  `BAR_STYLE`, `add_bar`, and the route trail in `build`),
  `site/cities.yaml`, and `tests/test_site.py` (one new test).
- Verification:
  - `make check` on the staged tree: 1234 passed, coverage 93.81%.
  - Site built from the real outputs into a scratch folder, outside the
    snapshot: 48 pages.
    - The Berkeley destination map's trail is Home › Berkeley › All
      schools › (school), and its back label is "Back to All schools".
    - The joint map has both font rules: the map's own `/fonts/…` and the
      bar's `../../fonts/…`.
- Condition inventory:

  | Condition | Test or probe | Result | Note |
  | --- | --- | --- | --- |
  | export has map_name | test_a_route_map_s_breadcrumb_names_it_as_the_map_does | caught | crumb, back label, font |
  | export lacks map_name, several destinations | test_a_study_links_each_destination_s_own_map | caught | "Routes to all schools" kept |
  | one destination, no map_name | existing route tests | exercised | the study's name |

- Settled decisions (do not re-report):
  - The breadcrumb follows the map's own heading ("All schools"), as the
    export's documentation asks, rather than the site's earlier "Routes to
    all schools".
  - Two @font-face rules for one family on a route map resolve to the same
    file on the site, so this is harmless.
- Known limitations and out of scope:
  - walkbike also asked that guide pictures open full size. The site's
    `_enlargeable` already makes them do so on `how-to/maps.html` (18 of 18
    guide pictures in the build), so nothing changed.
  - The built crash maps in `output/` predate the "Stand-out corners"
    rename and show the old button name. They are rebuilt separately before
    publishing and are not part of this change.

## Review verdict, routes-08e-1 round 1

**Accepted.**

The 12 staged route references advance from 08c to 08e. Synthetic
fixtures using the staged naming and bar code exercised the export's
name, both older-export fallbacks, and the phone destination back
label. Chrome confirmed that the staged Public Sans file renders in
the joint map, destination map and crash map bars, while the fixture's
own map text kept its font. The implementer reported `make check`
passing 1234 tests and verified the real-output build. The reviewer
used the synthetic browser probe because the offline environment
lacked PyArrow for the focused Python site tests.
