# Review: city-d9

One file per task or PR. The implementer and reviewer take turns appending; neither
rewrites the other's text. Move to `plans/archive/` when the task completes.

## Current state

- Status: accepted in round 2
- Next action: commit, push, pull request
- Base commit: `e434bc7` (`main` 8d0088e with branch `print-rows`, pull request 113, merged in; the staged diff is this change only); snapshot: `/tmp/bsc-review/city-d9-r2/`
- Open findings: none (D9-001 resolved)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `city-d9-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-city-d9`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Sent (UTC): `2026-12-05T02:56:29Z`; expires (UTC): `2026-12-05T03:56:29Z`

## Handoff, round 1

- Tier: Small
- Intended behavior (the last items of issue 89, item 6):
  1. The city page's folded table of the model's top corners is headed "The top
     N, and why" (N its rows), not "Why these intersections?" under a list of
     three, so its five rows do not look like a mistake.
  2. A saved framing's PDF is listed as "Map of <intersection>" (or "Map:
     <name>"), with ", risky intersections" for a risk framing, not
     "<intersection> (map)" beside the word PDF.
  3. A route study's destinations are listed by name (case-folded), not in the
     export's order.
  4. A top corner on the city line with no city named across it reads "On the
     city line." like the others, not "On the city limit."
  5. `config/los_altos.yaml`: the five corner PDFs are the model's current top
     five in the city, in rank order, in place of five places of which two were
     not in any list. Names as the map names them (all five print a map at that
     corner).
- Changed areas: `site/build.py` (`city_page`, `_pdf_label`, `_route_links`),
  `report/ranking.py` (`_line`), `config/los_altos.yaml`; tests: three
  expectations changed to the new wording (each says so), and
  `test_a_study_s_destinations_are_listed_by_name` (fails on the base).
- Verification:
  - `make check` | staged tree | 1021 passed | bsc-implementer
  - Los Altos printed from this tree: five corner PDFs of two pages each, each
    framed on its corner at zoom 18.
- Settled decisions: none.
- Known limitations: none.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Review, round 1 of 3

Loop `city-d9-1`. **Round 1 verdict — Changes required.**

- **D9-001 — Blocking, confirmed.** `src/bike_safety_ca/site/build.py:1032`. The `city` filename bypasses the new saved-framing labels. I built a synthetic city page with an accepted `prints` entry `{name: city, at: Elm Street / Oak Avenue, zoom: 18}`. The PDF link reads `Crash map` and omits the named corner. Adding `view: risk` yields `Opening view (map, risky intersections)` for that same close-up. Apply the place label before treating `city` as the overview, and use the new map label format for the risk overview. A synthetic build with `{name: city, view: risk}` also retains the old parenthetical label.

All 88 tests in `tests/test_site.py` and `tests/test_report_ranking.py` passed from the snapshot. The Los Altos config parses with five distinct named corner framings, in the listed order and at zoom 18. The implementer's print verification supplies the evidence that those names resolve on the city map.

## Handoff, round 2

Snapshot: `/tmp/bsc-review/city-d9-r2/`. Sent (UTC): `2026-12-05T02:59:26Z`; expires 60 minutes later.

- D9-001 fixed: `_pdf_label` names any framing with `at` by its place first
  ("Map of <intersection>", ", risky intersections" for a risk framing),
  whatever its file is called; only then is `city` the opening view: "Crash
  map", or "Map of the opening view, risky intersections" (no parenthesis left in
  any label). `test_a_framing_at_a_corner_is_named_by_its_place_whatever_its_file`
  (both views; fails on round 1's tree); the opening-view test's risk label
  changed to the new wording.
- `make check`: 1023 passed.

## Review, round 2 of 3

Loop `city-d9-1`. **Round 2 verdict — Accepted.**

- **D9-001 — Resolved.** The city PDF link names the configured intersection in both views and adds the risk suffix where appropriate. The ordinary overview still reads `Crash map`, and the risk overview reads `Map of the opening view, risky intersections`. Verified all four labels on the published PDF link in synthetic site builds.

All 90 tests in `tests/test_site.py` and `tests/test_report_ranking.py` passed from the snapshot. No new findings. The implementer's round 1 print verification remains the evidence for Los Altos' real map framings.
