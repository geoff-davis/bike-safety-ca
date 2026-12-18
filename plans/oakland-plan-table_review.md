# Review: oakland-plan-table

## Current state

- Status: complete (accepted in round 2)
- Next action: PR open; merge waits on Geoff
- Base commit: `08093e9`; snapshot: `/tmp/bsc-review/oakland-plan-table-r1/`
- Open findings: none yet
- Decisions needed from the user: none (the merge waits on Geoff's word)

## Loop

- Loop ID and round: `oakland-plan-table-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-oakland-plan-table`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-15T20:55Z`

## Handoff, round 1

- Tree: `53aef3fdb1316d9ddec4e4320676083c696d8f6b`
- Tier: Standard
- Intended behavior and acceptance criteria:
  - Oakland's plan matching reads the 2019 bike plan's project spreadsheet
    (Geoff, 2026-12-15) instead of the 2022 LRSP. New free stage
    `python -m bike_safety_ca.plan_items table CITY` turns the tables a plan
    source names under `table` (segments: street from cross_a to cross_b;
    spots: street at cross_a) into the same items file `extract` writes, with
    `page: None` and `row` ("<table title>, ID <n>"), `project` and
    `status`. Rows whose `use` is in `skip` ("None": the plan keeps the
    street as it is) are left out. `names` maps the spreadsheet's spellings to
    the map's (six MLK spellings, a few typos); the quote keeps the table's words.
  - Reports cite such an item by its row, linked to the spreadsheet, not by a
    page: city_report `_plan_said`/`_plan_ref`, `plan_items._say`, build
    `lined_plans` (gives `row` where no page), advocate_report plan step
    ("by the row of the plan's project tables" in place of "by the page of the
    plan's PDF").
  - `plan_check.locate` (all cities): first looks for a junction whose
    streets have the types the plan gives, then by name alone as before; two
    names with one road_key must be two streets of the junction. Fixes Oakland's
    "26th Ave at E 27th St" landing on 26th Street, and "Broadway Ter at
    Broadway" landing on any Broadway corner. `intersections` now keeps the
    ranking's full street keys (with types); `_parts` is cached.
- Changed areas and affected producers and consumers: plan_items.py,
  actions/plan_check.py, site/city_report.py, site/build.py,
  site/advocate_report.py, config/plans/plan_sources.yaml (Oakland entry
  replaced), tests/test_plan_items.py, tests/test_actions.py.
- Verification: `make check` | staged tree | 1992 passed, lint and mypy clean | bsc-implementer-5.
  Real-data probes (not shown to the reviewer): every other city's saved items
  run through old and new locate: changes only where the new junction has the
  plan's street type (e.g. Cupertino "Ann Arbor Ct at Ann Arbor Ave"), plus two
  Mountain View items that name one street twice (now unplaced, so a "needs a
  human look", not a guess). A one-city Oakland build: the plan names 19 of 25
  places; 13 have a priority project or ranked intersection.
- Settled decisions (do not re-report): one plan per city, so the LRSP entry
  is replaced; Oakland's items files live in data/plans (not committed); the
  plan's type words are not trusted alone (a lenient pass stays); segments are
  still the straight line between their two ends, as for every city.
- Known limitations and out of scope: a plan street with a type still meets a
  map key with none (map "BROADWAY"), so "Broadway Ter" at a corner of
  Broadway alone is still placed there; renamed streets (Oakland's 20th St,
  now Thomas L. Berkley Way) are not mapped.

## Verdict, oakland-plan-table-1, round 1

- OPT-01 (confirmed, blocking) in `src/bike_safety_ca/site/city_report.py:1328–1340` and `_in_plan` at line 1402. Two valid segment rows on Oak St from A St to B St, ID 1 (Bike Lane, Short Term, priority No) and ID 2 (Separated Bikeway, Vision, priority Yes), both survive `report_lines` as in-plan items. The rendered report cites only ID 1 and omits the priority project. The PDF deduplication key treats both as the same use because both have type bike. Include the table row citation in the key for table items so distinct project rows survive while repeated hits on one row still collapse. Test the rendered citations and preserve PDF deduplication.
- OPT-02 (confirmed, nonblocking input handling) in `src/bike_safety_ca/plan_items.py:379–385,416–423`. With a trailing space on the CSV header "Recommendation " (with a trailing space), an unchanged segment with value `None` becomes an item with an empty project. Consider validating configured columns before writing the items file so a changed export cannot silently bypass the skip rule.
- The staged diff passed the reverse application check. All 332 focused tests passed. Both reproductions used synthetic rows with the Oakland column mapping. I did not inspect the real spreadsheet or built reports.
- Verdict: changes required

## Handoff, round 2

- Tree: `52e56374951c930ac6349d1d338e595683d3bed6`
- OPT-01 fixed: `city_report._distinct` keys on the item's table `row` too, so
  two rows at one place are both said; one row met twice, and PDF items, still
  collapse. Test `test_two_rows_of_a_project_table_at_one_place_are_both_said`.
- OPT-02 fixed: `table_items` stops (SystemExit naming the column) when a
  column the source names is not in the table's header. Test
  `test_a_column_the_table_lacks_stops_the_run`. The real Oakland tables still
  read (859 items).
- Verification: `make lint`, `make typecheck` clean; tests/test_plan_items.py
  and tests/test_actions.py: 175 passed.

## Verdict, oakland-plan-table-1, round 2

- OPT-01 resolved. With the Oakland mapping and synthetic rows, the rendered city report cites both projects on the same stretch exactly once, including the priority project. The PDF deduplication regression test passed.
- OPT-02 resolved. A padded Recommendation header stops the import and names the missing column.
- The staged diff passed the reverse application check. All 334 focused tests passed across two runs. Chrome exited with SIGTRAP in the sandbox on the briefing print test, which passed separately outside it. I did not inspect the real spreadsheet or built city reports.
- Verdict: accepted
