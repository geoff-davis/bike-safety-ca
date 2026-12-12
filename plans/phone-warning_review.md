# Review: phone-warning

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `edf30e5db899569d029c466bb6b1b73bc1bfb466` (origin/main); snapshot: `/tmp/bsc-review/phone-warning-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `phone-warning-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-phone-map`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-12T23:35Z`

## Handoff, round 1

- Tree: `e011a5a40c52492430a7cffb36167b040aafc704`
- Tier: Small
- Intended behavior (GitHub issue #305): on a phone with the sheet lowered, the
  reporting warning was its first sentence cut to one line with an ellipsis
  ("Police reporting appears to have cha…" at 390 px). Now the lowered sheet
  shows a short line that fits whole and wraps, "⚠ Crash counts may be
  incomplete.", with Read more beside it. Read more raises the sheet and shows
  every sentence, with the dates and agencies (unchanged behaviour). Raised, on
  a desktop and on paper the short line is hidden and the warning is as before.
  The same box is drawn in every view (crashes, risky, stand-out), so all get
  it. A city with no warning draws no box, as before.
- Changed: `report/movement_map.html` (`warnBox` adds `<p class="wshort">`
  after the sentences when the warning is not open; CSS hides it by default and,
  lowered on a phone, shows only it); test in `test_movement_page.py`.
- Verification: `make check` | tree above | 1844 passed | none |
  bsc-implementer-4. Headless Chrome at 320 x 844 on the built Los Altos crash
  map with this diff: the lowered sheet shows "⚠ Crash counts may be
  incomplete." on two lines, whole, with Read more beside it, under the
  "166 of the 166 crashes" line. Print path unchanged (`all` is true on paper,
  so no short line). Shared crash link and phone filter layout untouched.
- Settled decisions: the short line has no dates (the issue puts dates and
  agency details behind Read more). #310 (filter sheet and Copy link room) is a
  separate pull request.
- Reviewer: please end with the template line `- Verdict: accepted` or
  `- Verdict: changes required`, naming round 1.

## Verdict, phone-warning-1, round 1

Synthetic Chromium checks at 320 and 390 px showed the complete short warning and a visible Read more target in the crashes, risky intersections, and stand-out views. Read more raised the sheet and revealed the date and agency details. Lowering restored the short line. The shared crash opened at 390 px. The desktop map and printed PDF showed the detailed wording appropriate to their state.

The reverse staged-diff check and all 443 targeted movement-page and site tests passed.

- Verdict: accepted
