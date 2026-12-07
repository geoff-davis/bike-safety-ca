# Review: cityline

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `80cc029`; snapshot: `/tmp/bsc-review/cityline-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `cityline-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `../bike-safety-ca-cityline`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-07T19:26:15Z`

## Handoff, round 1

- Tier: Standard
- The bug (found by Geoff on a real city's map): a pooled report, whose
  area is several cities fitted together and whose map shows one city
  plus a margin (`map_margin_m`), drew the whole pooled area's edge as
  the line and called it "Edge of the area this map covers". The map
  covers the city and its margin, and the city's own line was missing.
- Intended behavior: wherever the config has a city limit, the line on
  the crash map is the city limit and the key says "City line"
  (`line_is_city` true). Only a custom area with no city limit has its
  own edge drawn, named as before. The margin is measured from the same
  city outline (no change in result). The "with corners on the city
  line" label still needs the outline to be the city limit.
- Changed areas: `report/__main__.py`, the `build` docstring in
  `report/movement.py`, `tests/test_commands.py`.
- Verification:
  - `make check` | worktree, staged | 1105 passed | none | bsc-implementer.
  - The report command on the made-up town (area Alder and Birch, limit
    Alder): the page's line is Alder's rings and LINE_IS_CITY is true.
    This test fails on main (checked).
- Settled decisions: the city is what the map is about; the pooled area
  is how the model is fitted, not what is shown.

## Review, round 1

**Verdict — accepted (cityline-1, round 1 of 3).**

I ran the report CLI on synthetic Alder and Birch inputs. The pooled map drew the Alder limit and labeled it “City line” both with and without a 100m margin. The margin still filtered the displayed crashes. The city-only outline kept its “with corners on the city line” option, and a custom area with no selected city limit drew its own boundary and used the area caption.

All 318 focused tests across the movement page, report, report ranking and CLI suites passed with warnings treated as errors. No blocking findings remain.
