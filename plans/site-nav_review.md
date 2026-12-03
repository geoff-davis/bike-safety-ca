# Review: site-nav

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `05b0ff7`; snapshot: `/tmp/bsc-review/site-nav-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `site-nav-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `../bike-safety-ca-site-nav`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-03T03:51:19Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior (asked for by Geoff; design in `plans/site-nav.md`):
  - Breadcrumb bar on every page (`_crumbs`, `Trail`): Home, then where the
    page sits, the last step unlinked; "Credits · Source code" on the right.
    Hidden in print (`style.css`: `header, nav.actions`; report pages and
    map pages have their own print rules).
  - Map pages (`add_bar`): a walkbike-routes map has an empty
    `<div id="site-bar"></div>` (contract: walkbike-routes
    `docs/site-export.md`, "Site bar"); the bar goes inside it. The crash map
    has no slot, and its layout (a flex column) makes room, so the bar is
    inserted after `<body>` (`insert=True`), after its preview picture is
    taken. A route map without the slot is left alone; two slots are refused.
  - Route studies: `files.destinations` (id → file) lists each destination's
    own map; the build copies those (file name only) and the city page links
    "Routes to all schools" plus an expandable list. A study of one
    destination shows none (its joint map is that destination's).
    `site/cities.yaml` points Los Altos at the new exports.
  - Injury pages (`SCREEN`): on screen the site's type and header rule;
    printed, the report's own. City page buttons all styled alike.
  - Risk wording (`report/ranking.py`, `movement_map.html`, city page, guide):
    the estimate is shown per 10 years (estimate × 10 / calendar years, a part
    year counted whole; `ranking.scale`, `unit`), called a rate for comparing
    corners, not a forecast, with the tested claim (`ranking.TESTED`). Circles'
    floor is half a crash per 10 years. Years unknown: shown over the years
    used, unscaled.
  - Printed top-corners list: its footer credited EpiCenter (hospital data);
    `pdf.page`/`write` take a `credit`, and the list passes TIMS/CCRS/OSM.
- Verification: `make check` | 05b0ff7 + this change | exit 0, 767 passed |
  slow tests deselected | implementer. Site, four city maps and PDFs rebuilt
  locally; screenshots of every page kind; printed to PDF, no bar on any
  page (site pages, injury pages, crash map, a school map).
- Settled decisions (do not re-report): "crash", not "accident"; "Source
  code" as the link label; per-10-year rate and its wording (Geoff); whole
  calendar years in the scale (the ranking records only years); internal
  names (`?view=risk`, `predicted-risk.pdf`, `#model`) kept.
- Known limitations: Mountain View and Palo Alto still point at exports
  without per-school maps (new ones are coming); the downtown study's folder
  name changed with walkbike's new study title (nothing published yet).

## Reviewer verdict, round 1

- Verdict: **changes required, round 1**.
- **SN-1 (P2, confirmed): unknown ranking years acquire an invented denominator in the report command.** Location: `src/bike_safety_ca/report/ranking.py:92,105,159` and its caller `src/bike_safety_ca/report/__main__.py:134`. The caller still uses `ranking.period(args.ranking, years)`, falling back to the crash table's years when the ranking has no year metadata. The new conversion now scales the ranking's estimates by that fallback, although the training period is unknown. For the existing made-up ranking fixture (no `first_year`/`last_year`, estimate 4.25), a crash table spanning 2020–2024 makes the report map and top-corners list claim 8.5 crashes per 10 years; the city page correctly keeps 4.25 over the years used. Changing the crash table changes the published rate for the same ranking. This breaks the stated unknown-years behavior and can change which circles meet the floor. Preserve unknown ranking years through the report command (or otherwise distinguish a known training period from a display fallback) before applying the conversion, and cover that caller path with a regression check.
- Validation: snapshot `tests/test_site.py` and `tests/test_report_ranking.py`: **27 passed**. Independently reproduced SN-1 with the existing synthetic fixture and the report command's exact `ranking.period(path, crash_years)` call; no real records used.
- Review confined to the named snapshot and this handoff. No implementer source, staged files, real-record data or generated outputs were inspected or changed.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/site-nav-r2/`
- SN-1, fixed: `ranking.ranked_years(path, crash_years)` gives a ranking's
  recorded years only, None when it records none (never the crash table's);
  the crash table's years only with no ranking. The report command uses it
  (`report/__main__.py`). Test:
  `test_a_ranking_without_its_years_is_not_dated_by_the_crash_table`
  (4.25 stays 4.25 "over the years used" with a 2020–2024 crash table).
  Side effect, intended: an old ranking's counts are no longer dated by the
  crash table either; they say "the years used", as the site already did.
- Verification: `make check` exit 0, 768 passed.

## Reviewer verdict, round 2

- Verdict: **accepted, round 2**.
- **SN-1 resolved (confirmed):** the report command now calls `ranking.ranked_years(args.ranking, years)`, which preserves unknown ranking years as None. The synthetic regression case keeps 4.25 unscaled with the label "over the years used", uses the recorded training years when available, and preserves crash-table years when there is no ranking.
- No additional correctness findings in the updated staged snapshot.
- Validation: ran the snapshot's `tests/test_site.py`, `tests/test_report_ranking.py` and `tests/test_movement_page.py` using its own `src`, with bytecode and pytest cache writes disabled: **50 passed**.
- Review confined to `/tmp/bsc-review/site-nav-r2/` and this handoff. No real-record data or generated outputs inspected. Acceptance does not authorize a commit, push or merge.
