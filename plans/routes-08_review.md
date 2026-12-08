# Review: routes-08

## Loop

- Loop `routes-08-1`, round 1 of at most 3; implementer `bsc-implementer-2` (pane `wF:p4`), worktree `../bike-safety-ca-routes-08`; reviewer `bsc-reviewer` (pane `wF:p2`); started `2026-12-08T06:27:03Z`, expires `2026-12-08T07:27:03Z`.
- Base `1328928`; snapshot `/tmp/bsc-review/routes-08-r1/`.

## Handoff, round 1

- Intended behavior: point the 12 route studies in `site/cities.yaml` at walkbike-routes' exports of 2026-12-08 (built from walkbike-routes main 8dc7a63, with Geoff's go-ahead relayed by walkbike-implementer), replacing `_2026-12-07b`. They add the route maps' phone layout (a bottom sheet on narrow screens) and a fix so a pasted map link is not overwritten by an early map move. Same routes and scoring.
- Changed: `site/cities.yaml` only, 12 lines, `_2026-12-07b/site` to `_2026-12-08/site`.
- Checked (the export folders are outside the repository and not in the snapshot): each `site.json` is byte-identical to 07b's; every html/pdf/png/svg/json/csv/geojson/webp file it lists exists (0 missing of 20 to 95 per study); each study has its `.done` marker. A full site build with this config ran without errors and wrote `fonts/public-sans-latin.woff2`, which the maps link. In Chrome, two route maps in a 390px and a 320px frame: the site's 52px phone header (#167) sits above the map's own controls and bottom sheet, page scrollWidth equals the viewport.
- Settled: publishing is Geoff's call and not part of this change.
- Verification: `make check` | staged | passed (exit 0) | bsc-implementer-2.

## Review verdict, routes-08-1 round 1

- Verdict: **accepted**, round 1. No correctness findings in the staged changes.
- Verification: parsed both versions of `site/cities.yaml` and checked the raw diff. All twelve unique study paths moved from the 2026-12-07b export to the 2026-12-08 export, preserving each study's city and order and every other setting.
- The external exports are outside the review snapshot. Their manifest comparisons, completeness checks, full site build, and mobile renders come from the implementer's handoff, which also reports that `make check` passed.
