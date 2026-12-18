# Review: hospital-tables (#312, part 2)

## Current state

- Status: ready for reviewer
- Next action: reviewer reviews round 1
- Base commit: `d48940a45cdfef7ab255f87e0d0e31b6c927862b`; snapshot: `/tmp/bsc-review/hospital-tables-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `hospital-tables-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-hospital-tables`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-13T04:31:24Z`

## Handoff, round 1

- Tree: `c8102610a12483e0b15f34563ff6141f2684bce1` (the staged files, this file aside)
- Tier: Standard
- Intended behavior and acceptance criteria (issue #312, the part left after PR 347):
  - Overlapping estimates, youngest ages especially, no longer read as if one had won.
    `profile._pick` names groups that could each be the highest or lowest in the
    frame's own order (age order, youngest first) instead of by the middle of their
    ranges, gives each figure with its group ("0 to 6% at 0–9 and 2% at 15–19"), and
    says why: "(their figures overlap: too close to tell apart)" (`TIED`). Tied
    groups show their full range even where the line otherwise gives one point
    ("about 3%" would hide the overlap): `_AS_RANGE` maps `_rate_point`/`_share_point`
    to the range formatters. A lone winner is unchanged.
  - Each chart's note links its table(s) in the appendix: `TABLES_AT` (id, title),
    `_table_head` writes the appendix `<h3 id=...>` as raw HTML in the Markdown,
    `_see` writes `The figures as a table, in the appendix: [title](#id)`. The
    e-bike chart links its by-age and by-sex tables; the trend-rates chart links the
    two by-year tables; a county (no admitted chart) links the by-age admitted table
    from the all-ages table note under that section.
  - `pdf._block` accepts attributes on an opening tag, so a heading with an id is still
    kept with its table on the printed page (`KEPT`).
  - Reprint: `site/cities.yaml` points the state profile and the nine county profiles
    at `output/hospital_r4/`, regenerated with this code by `hospital.profile` from
    the same EpiCenter tables (the reviewer cannot open output/; the implementer diffed
    the state report against r3: only the wording above changed).
- Changed areas: `hospital/profile.py`, `hospital/pdf.py`, `site/cities.yaml`,
  `tests/test_hospital_profile.py`. Consumers: `site/build.py` `_report_lead`
  (reads the first list item of each h2 section; unchanged) and the report page.
- Pattern inventory: every `_pick` caller (`key_points` top/used/struck, `_ends` via
  `_admitted_line` and `_vehicle_line`) gets the new tie wording; `_names` strips the
  new suffix. Every appendix table that a chart draws gets an id; the trend-vehicle
  table sits right under its chart in the body and needs no link.
- Verification:
  - `make check` on the staged tree: 1870 passed (bsc-implementer-5).
  - New tests: `test_groups_too_close_to_tell_apart_show_their_overlap_youngest_first`,
    `test_each_chart_links_to_its_table_in_the_appendix` (every link lands on an
    appendix id; the heading stays in a keep block with its table: fails without the
    `_block` change, checked). `test_a_group_is_named_alone_...` updated for the
    new order and wording.
  - A scratch site build from the staged cities.yaml: 49 pages, no errors; on the county
    and state report pages every `href="#..."` has its id, 8 table links each.
- Condition inventory:

  | Condition | Test or probe | Result | Note |
  | --- | --- | --- | --- |
  | tie of 2–3 groups | overlap test, _pick test | caught | age order, ranges |
  | more than 3 tie | _pick test | caught | None as before |
  | lone end | _pick, one-clear-end tests | caught | unchanged text |
  | county (no admitted chart) | scratch build | checked | link in table note |

- Settled decisions (do not re-report): wording "their figures overlap: too close to
  tell apart"; links placed in the chart notes, before the chart note on bars; ids
  prefixed `table-`; new folder `output/hospital_r4` (old ones stay on disk).
- Known limitations and out of scope: chart label size at 390 px is unchanged here.

## Verdict, hospital-tables-1, round 1

- No blocking findings. All 154 site and hospital profile tests passed. A three-way tie kept age order and displayed each range with its age group. A lone lowest group retained its own figure, and four possible highest groups yielded no selection.
- Synthetic statewide and county profiles each had eight unique appendix link targets on the site and eight named destinations in Chromium PDFs. A profile without trends had six links, all resolved. The ten profile paths use hospital_r4. The regenerated reports were outside the snapshot and were not inspected.
- Verdict: accepted
