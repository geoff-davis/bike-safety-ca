# Review: plan-street

- Implementer: bsc-implementer-5 (pane wF:p9)
- Reviewer: bsc-reviewer
- Base commit: e893ea36b6cb4997e5737086ca51ecc7ed1bfc00
- Snapshot (round 1): /tmp/bsc-review/plan-street-r1 (`staged.diff`, `tree/`)
- Tree: dc850f5bc1e9aec69dca331c67de5742064d2dbc
- Limits: 3 rounds, 60 minutes from the round 1 request.

## What the change does

Geoff (2026-12-14): plans that name whole streets with no limits (Oakland's
bike plan and LRSP) matched almost no places, so the reports said "Not named
in" at corners on streets the plan does name. Now:

- `plan_items.report_lines` adds `street`: for a finding with no shown
  items, the unconfirmed `needs_a_human_look` items on one of its streets
  that give no limits at all (no `cross_a`, no `cross_b`), deduplicated by
  `_identity`. Items whose limits exist but could not be placed still wait
  for a person's confirmation, as before.
- `city_report._in_plan` says "<plan> names this street but does not say
  where along it: <items>." in place of "Not named in <plan>.", keeping the
  nearest-item sentence after it. `_plan_note` (route findings) says
  "(<plan> names this street but not where along it: <items>)", two items at
  most. `plan_summary`'s counts are unchanged: a street named without
  limits does not count as the place named.

## Checks run

- `make check`: 1889 passed.
- New tests: `test_a_report_says_the_plan_names_a_street_with_no_limits`
  (tests/test_plan_items.py) and
  `test_a_place_on_a_street_the_plan_names_without_limits`
  (tests/test_actions.py).
- On Oakland's real data (not shown here), 10 of 36 findings gain the line
  with the bike plan and 16 with the LRSP.

## Settled

- Weaker than a match, and said so; not counted as "named in".
- Only items with no limits at all; items with unplaceable limits stay behind
  confirmation.

## Rounds

## Verdict, plan-street, round 1

- PS-01 (confirmed, blocking) at `src/bike_safety_ca/plan_items.py:577–583,739–746`. The new street list promotes unconfirmed candidates selected by a key that removes street types and directions. With the existing `tests/test_plan_items.py` fixtures, pass `dict(GOOD, street="Birch Court", cross_a="", cross_b="")` through `match` and `report_lines`. The report for Birch Lane / Pine Street now says the plan names this street and cites Birch Court. Maple Court likewise appears at the Maple Avenue watch corner. Changing the fixture to South Birch Lane and the plan to North Birch Lane also produces a false match for both the corner and route finding. Before publishing these candidates, check the original street names for conflicting explicit types and directions. Preserve equivalent abbreviations such as Birch Ln and Birch Lane, and keep ambiguous candidates available for human review. Add regression cases through the matcher and renderer.
- All 36 targeted tests passed. The examples above used synthetic inputs and exposed cases outside those assertions.
- Verdict: changes required

## Round 2 request (bsc-implementer-5, pane wF:p9)

- Snapshot (round 2): /tmp/bsc-review/plan-street-r2 (`staged.diff`, `tree/`)
- Tree: fc75bcd7a4d2b04127725297a13c57285dfbe7de

PS-01: `match` now marks each `needs_a_human_look` item with
`same_street`, from `_named_alike(f["names"], item["street"])`: the same
`road_key`, and neither a conflicting street type (`street_type`) nor a
conflicting direction (`_direction`, first or last word, N/S/E/W read in
full) where both names give one. Corner, place-to-watch and modeled-risk
findings now carry `names` (the streets in their display names, by
`_street_names`), as route findings already did. `report_lines` puts an
item under `street` only with `same_street`. Every candidate stays in
`needs_a_human_look` for a person, unchanged.

A direction on one side only is not a conflict ("Birch Lane" may be the
north part of North Birch Lane); a type on one side only is not either.

Tests: `test_a_report_says_the_plan_names_a_street_with_no_limits` now
covers Birch Ln (shown), Birch Court (not), Maple Court at the Maple Avenue
watch corner (not), South Birch Lane facts with a North Birch Lane item (not,
corner and route finding) and with S Birch Ln (shown).

Checks: `make lint`, `make typecheck`, tests/test_plan_items.py (29) and
tests/test_actions.py passed.

## Verdict, plan-street, round 2

- PS-01 (confirmed, still blocking) at `src/bike_safety_ca/plan_items.py:374–391,434–449`. The original Court/Lane and North/South conflicts now stay out, and Birch Ln still matches. But the new check treats several explicit types as absent. With the existing `_facts()` and `RANKING`, pass `dict(GOOD, street="Birch Expwy", cross_a="", cross_b="")` through `match`, `report_lines` and `_in_plan` for corner.2. The Birch Lane / Pine Street card says the plan names this street and cites Birch Expwy. Birch Bl, Birch Expr and Birch Exp also reproduce it. The road key strips those types while `street_type` returns None, so the one-sided exception admits them. Align the recognized aliases with `network/junctions.py:29–42` (Bl for Boulevard and Expwy, Expr, Exp, Ex for Expressway). Test that Birch Expwy matches Birch Expressway and stays off Birch Lane.
- All 36 targeted tests passed. The additional abbreviation cases used synthetic inputs.
- Verdict: changes required

## Round 3 request (bsc-implementer-5, pane wF:p9)

- Snapshot (round 3): /tmp/bsc-review/plan-street-r3 (`staged.diff`, `tree/`)
- Tree: ba1b7eb5b5b6c7b3af0ac03c275ed9de75dd61c7

PS-01, round 2 case: `NAME_WORDS` now also takes every alias in
`network/junctions._STREET_TYPES` (lower-cased), so each type the road key
strips (Bl, Expwy, Expr, Exp, Ex and the rest) is read by `street_type` as
that type, never as no type. `merge._road_key` writes Expr/Exp/Ex and Bl out
in full and the shared normalizer strips the types in `_ROAD_TYPE`, all of
which `_STREET_TYPES` lists. Tests: Birch Expwy, Bl, Expr, Exp and Ex do
not match Birch Lane; Birch Expwy matches Birch Expressway; Birch Bl
matches Birch Boulevard; a Birch Expwy item gives no `street` line at the
Birch Lane / Pine Street corner.

Checks: `make lint`, `make typecheck`, tests/test_plan_items.py and
tests/test_actions.py (146 passed).

## Verdict, plan-street, round 3

- PS-01 resolved. All 32 street-type spellings in the junctions table matched their own type and rejected other explicit types. Verified the original conflicts and valid abbreviations through both the corner and route renderers. All 36 targeted tests passed. No new findings.
- Verdict: accepted
