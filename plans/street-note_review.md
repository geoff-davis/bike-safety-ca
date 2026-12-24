# Review: street-note

## Current state

- Status: complete
- Next action: none; accepted in round 3
- Base commit: `79789f5936f9e4ad8fd53550971f44cbae09c27a`; snapshot: `/tmp/bsc-review/street-note-r3/`
- Open findings: none
- Decisions needed from the user: merge and publish, both held

## Loop

- Loop ID and round: `street-note-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-street-note`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-24T18:14:29Z`

## Handoff, round 1

- Tree: `ce4fa35ef3fba6d3524bbb63751e1b4845cc1f50`
- Tier: Standard
- Intended behavior and acceptance criteria: a stand-out corner gets a "whole street"
  note when (1) it no longer stands out once nearby mid-block crashes, capped, are in
  the background, (2) one of its streets has at least twice the mid-block crashes
  within half a mile of any other, and (3) that count is at least 3 and above the 90th
  percentile of the city's corners at both a quarter and half a mile. The note changes
  no ranking, order, rank number, evidence wording or list membership.
- Changed areas: new `model/street_note.py` writes `street_notes.json` beside the
  ranking; `report/corner_states.py` reads it; `site/corner_pages.py`,
  `site/build.py`, `style.css` and `report/movement_map.html` show it; methods page and guide.
- Verification: `make check` on the staged files, 2,620 passed, by the implementer. Seen in a
  browser: corner page, city list and map pop-up at 390 px, a shared link to a corner,
  and print preview (page 1).
- Conditions: the rule, a missing notes file, notes from another ranking and unchanged lists
  are covered in `tests/test_street_note.py`.
- Settled decisions (do not re-report): the model stays as it is; counts for (2) and (3)
  run past the city edge, so a shared corner reads the same in both cities; a city with no
  notes file shows no note; reports and decks do not show it.
- Known limitations and out of scope: every city's notes and pages need rebuilding before a publish.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| SN-01 | medium | yes | `model/street_note.py` | fixed | `in_years` keeps the crashes used for the refit, counts and percentiles to the years shown; `test_only_crashes_in_the_years_the_note_names_are_counted` |

## Verdict, street-note-1, round 1

- Tree: ce4fa35ef3fba6d3524bbb63751e1b4845cc1f50
- SN-01 (confirmed, blocking) in `src/bike_safety_ca/model/street_note.py:162–179`. The note dates its count using the first and last years of crashes placed at intersections. Both the refit and street counts use mid-block crashes from config.first_year onward without those bounds. In a synthetic probe with placed crashes spanning 2016–2025 and three nearby mid-block crashes in 2015, 2015 and 2026, the qualifying note reported three in 2016–2025. The actual count for those years was zero. Use one consistent period for the refit, counts, percentiles and displayed dates. Add a regression covering years with only mid-block crashes.
- Verification ran 19 passing tests in test_street_note.py and test_corner_states.py. The synthetic probe stubbed the spatial assignment and model outcome to isolate date selection and counting.
- Verdict: changes required

## Handoff, round 2

- Tree: `d76fe4f53932665de59ed0f23be8d890c26f3ad6`
- SN-01 confirmed and fixed: the crashes between corners are now kept to the first and
  last year of the crashes at the corners, the years the note shows, before the refit,
  the counts and the percentiles. A test covers years with only mid-block crashes.
- Effect on real data: none. The implementer reran all 22 cities, and each city has the
  same notes, counts and percentiles as before.
- Verification by the implementer: `make lint`, `make typecheck`, and
  `tests/test_street_note.py` with `tests/test_corner_states.py` (20 passed).

## Verdict, street-note-1, round 2

- Tree: d76fe4f53932665de59ed0f23be8d890c26f3ad6
- SN-01 verified fixed. The inclusive date filter runs before both the refit and the street counts used for percentiles. No blocking findings remain.
- The original synthetic case now produces no note. Three in-period crashes including both endpoints produce a count of three. Moving one outside the period correctly suppresses the note. These probes stubbed spatial assignment and model outcome. All 20 focused tests passed and the staged diff passed the reverse application check.
- Verdict: accepted

## Handoff, round 3

- Tree: `03d21660f6557e1a5394b3056c1dd77f745396c1`
- Why another round: #519 merged after round 2 and also edits `report/movement_map.html`, so
  the reviewed file is no longer the one that would merge. The user has said to merge #520.
- What changed since round 2: only GitHub's clean merge of main (`bbdc79f`, #518 and #519)
  into the branch, commit `54d3ac9`. No line was edited by hand.
- Please check: the two changes to `movement_map.html` work together, in `unPop` and nearby.
- Verification by the implementer: `make check` on the merged tree, 2,623 passed.
- `staged.diff` is this tree against main; `merge.diff` is this tree against round 2's commit.

## Verdict, street-note-1, round 3

- Tree: 03d21660f6557e1a5394b3056c1dd77f745396c1
- No blocking findings. The merged `unPop` retains the street note and study link alongside the timeline. Only sourced changes get links, and the timeline mentions public records when any change has a source.
- All 36 focused tests passed. Six Node checks exercised the merged popup with and without a street note across empty, unsourced and mixed timelines using synthetic inputs and stubbed map dependencies. I did not repeat browser checks.
- The merge diff passed the reverse application check. The diff against main passed except for the handoff itself. The snapshot holds the round 2 record and the current round 3 handoff matched the diff's file hash before this append.
- Verdict: accepted
