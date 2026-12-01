# Review: routes-by-mode

## Current state

- Status: complete (round 1 accepted)
- Next action: commit when the user asks
- Base commit: `6103913`; snapshot: `/tmp/bsc-review/routes-by-mode-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `routes-by-mode-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-routes-by-mode`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-01T20:01:51Z`

## Handoff, round 1

- Tier: Small
- Problem (walkbike-routes, at Geoff's request): a study's `priority` is
  one list ordered by mode (walking first), worst first within each, so the
  city page's first five were all walking. Walking and cycling are scored on
  different factors and must not be ranked against each other.
- Change: `site/build.py` `_priorities(entries)` returns, per mode,
  (heading, list items) for the first `TOP` entries of that mode in export
  order: `walk` then `bike` (`MODES`), any other mode after, by name.
  The city page shows "Where routes meet risk, walking:" and "..., cycling:"
  lists; the per-item "(mode)" is dropped as the heading says it. No
  priority entries: no lists, as before.
- Test: walking and cycling apart, each capped at `TOP`, order kept,
  empty input.
- Verification: `make check` passed (implementer); real site rebuilt,
  Los Altos schools shows five walking and five cycling places.

## Review — routes-by-mode-1, round 1

Verdict: **accepted, round 1**. No findings.

Reviewed `_priorities`, its city-page caller and the added regression. Entries are filtered by mode before the TOP cap is applied, preserving export order within each mode. Walking precedes cycling; additional modes follow by name. Heading and item escaping remain correct, and an empty priority list renders no risk lists. The helper does not compare scores across modes or reorder priorities within a mode.

Executed the actual AST-extracted helper and the supplied test function; both passed. Additional interleaved-input cases passed for separate caps, stable within-mode order, unknown-mode ordering, missing mode and HTML escaping. Executed the actual city-page function with synthetic data-access/shell stand-ins and confirmed separate walking/cycling lists, omitted sixth entries and no redundant per-item mode labels. Both changed Python files compile.

Full site generation, the reported `make check` and real-site output were not independently reproduced; dataframe/project dependencies are absent. No external exports, protected paths, records or real maps were opened.

Ledger: no findings; routes-by-mode-1 accepted at round 1. Implementer releases the reviewer lock. Acceptance does not authorize commit, push, merge, publication or deployment.
