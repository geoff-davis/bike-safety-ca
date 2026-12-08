# Review: map-standout

## Current state

- Status: ready for reviewer
- Next action: accepted in round 1; commit and open the PR
- Base commit: `89e95e3`; snapshot: `/tmp/bsc-review/map-standout-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-standout-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer`
  (Claude), pane `wF:p1`, worktree `../bike-safety-ca-standout`
- Reviewer: `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 60 minutes after the request is sent

## Handoff, round 1

- Tier: Small
- Intended behavior (#132, Geoff 2026-12-08: "Those titles sound
  good"; the crash map's part, with bsc-implementer-2 doing the pages
  and text): the unusual-corners view is named where readers see it.
  Full name in the panel's heading, the key's heading and the printed
  title: "More crashes than similar corners" (was "Corners with
  unusually many crashes"). Where space is tight: the view button
  "Stand-out corners" / short "Stand-out" (was "Unusual corners" /
  "Unusual"), the view menu "stand-out corners", the filter line's
  count "N stand-out corners", and the pop-up of a corner not in the
  list "Not one of the stand-out corners." "Expected" stays on the
  risky view only (the unusual view had none). File names and
  `?view=unusual` are unchanged. The model link keeps
  `#56-corners-with-unusually-many-crashes`: bsc-implementer-2's PR
  keeps that id alive beside the renamed heading.
- Changed areas: `movement_map.html` (strings and two comments);
  `tests/test_movement_page.py` (six expected strings follow the new
  wording, Geoff's decision above; one new test);
  `docs/demo/crash_movement_map.html` rebuilt from the demo per
  `docs/demo/README.md` (made-up crashes only). It was behind the
  template, so it also takes this week's print and phone changes; its
  `DATA` is identical to the old file's (991 rows).
- Verification: `make check` | staged | 1165 passed | slow skipped |
  bsc-implementer.
- Worth checking: "Stand-out" is a little longer than "Unusual" in the
  phone's control row.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Review verdict, map-standout-1 round 1

**Accepted.** No blocking findings.

The staged map opened on `?view=unusual` in Chrome with synthetic data. The heading, key, selector, count, unlisted-corner popup and PDF title used the agreed labels. The three controls fit without clipping at 320, 360, 390 and 480 px. The longer label did not change the control row geometry at the tested tablet and desktop widths. The regenerated demo opened offline, and the serialized contents of its 991 made-up crash rows matched the prior file byte-for-byte. The implementer reported `make check` passing.
