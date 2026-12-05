# Review: made-with

## Current state

- Status: complete (accepted in round 1)
- Next action: commit, push, pull request
- Base commit: `a76220d`; snapshot: `/tmp/bsc-review/made-with-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `made-with-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-city-d9`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-05T20:50:59Z` (sent `2026-12-05T19:50:59Z`)

## Handoff, round 1

- Tier: Small
- Intended behavior: the line closing the risky-intersection lists and the
  hospital reports read "*Source code, free and open source: github.com/…*"
  instead of "*Made with bike-safety-ca, free and open source: …*" (Geoff:
  readers do not know the project's name). Follows #118.
- Pattern inventory: `links.MADE_WITH` is the only source; used by
  `report/ranking.py`, `hospital/report.py`, `hospital/ebike.py`,
  `hospital/profile.py`. No other "Made with" in `src/`.
- Verification: `make check` 1026 passed; the new assertion in
  `tests/test_report_ranking.py` fails on the base.
- Settled decisions: wording (Geoff approved); outputs are reprinted outside
  the repository afterwards.

## Review, round 1 of 3

Loop `made-with-1`. **Round 1 verdict — Accepted.**

No findings. All 62 tests in `tests/test_report_ranking.py`, `tests/test_hospital_report.py` and `tests/test_hospital_profile.py` passed from the snapshot. I also generated the risky-intersections list, county report, statewide e-bike report and statewide profile from synthetic fixtures. The HTML used for printing each report contains one “Source code, free and open source” credit with the visible GitHub address linked to the repository. Existing PDFs pick up the wording when they are reprinted.
