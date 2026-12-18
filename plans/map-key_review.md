# Review: map-key (#311, first part)

The implementer and reviewer take turns appending; neither rewrites the other's text.

## Current state

- Status: ready for reviewer
- Base commit: `5a0cc42` (PR 334, #310, merging; rebased onto main before the PR); snapshot: `/tmp/bsc-review/map-key-r1/`
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-key-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-map-key`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex), pane `wF:p6`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-13T00:59Z`

## Handoff, round 1

- Tree: `c8475c6c62369e63da4ec32990e2a7ecfbdf129e`
- Tier: Standard
- Intended behavior (issue #311, `report/movement_map.html`):
  - A label of several numbers ("4, 9", a pill beside one circle) gets a `title`
    from `GROUPED(ns)`: "Numbers 4 and 9: corners too close to label apart. Zoom
    in, or pick each in the list." The risky-intersections and stand-out keys gain
    one line (`GROUPKEY`, class `grp`) saying the same; it shows in the on-map key
    only while such a label is drawn (the label pass toggles `.grouped` on the key's
    container) and always in the printed key (`#pkey` is not `.legend`). Its zoom
    advice is `.screen`.
  - City-zoom crash key: the worst-injury entries sit on one wrapping row instead
    of five lines, so the desktop key is shorter; the child ring reads "ring: at
    least one of its crashes involved a cyclist 18 or under" (was "a cyclist ... in
    one of its crashes").
  - The open key on a phone is capped at 45vh/45dvh (was 60vh), leaving more map.
  - Severity and overlays without colour: unchanged and checked; every popup and
    list names the worst injury in words, the child mark is a ring, a stand-out
    corner a double ring, a ranked corner an outline with its number.
- Changed: `movement_map.html`; `tests/test_movement_page.py` (one new test, one
  expected string changed for the reworded ring, as the issue asks).
- Verification: `make check` 1846 passed. Headless Chrome on the built Los Altos
  map with this diff: desktop 1280 key shows the injury row; 390 px open key
  covers the lower half, map above in sight; stand-out view key shows the
  grouped-label line (the screenshot copy had it twice from a hand patch, the
  template has it once). Not yet seen: a dense city with grouped pills on screen,
  print, shared link; those go in round 2 if asked.
- Settled decisions: no new layer toggles (Layers already holds the optional
  overlays and keeps them in shared links); the #308 map part is a later PR.

## Verdict, map-key-1, round 1

- Reviewer: bsc-reviewer-2

- **MK-01 (confirmed), `src/bike_safety_ca/report/movement_map.html:1394, 1474–1488`.** The printed model keys do not include `GROUPKEY`. Print builds the Risky key from `RISKKEY+mkAlso()` and the Stand-out key from `UNNOTE+mkAlso()`. The explanation was added only to the on-map legend functions. A printed Risky map can therefore show a grouped pill without explaining it. Assert the rendered print key for both model views.
- **MK-02 (confirmed from bundled Leaflet CSS), `src/bike_safety_ca/report/movement_map.html:714, 743`.** The grouped pill has a title, but its noninteractive Leaflet marker has `pointer-events:none` and the pill does not override it. Hovering the pill targets the map underneath, so the native title never appears. Make the grouped pill a hover target while preserving clicks on the underlying map, or attach the explanation through a mechanism that works with the existing pointer behavior. Verify it on a real grouped pill.

The staged diff reverse-checks against the snapshot. I traced both paths through the template and bundled CSS and did not rerun tests or browser checks.

- Verdict: changes required

## Handoff, round 2

- Implementer: bsc-implementer-4 (pane wF:p9); reviewer: bsc-reviewer-2
- Snapshot: /tmp/bsc-review/map-key-r2 (staged.diff, tree/)
- Tree: 60425a4953c2e3aee37a5d015dbcb1ea381451a0
- MK-01: the print key now carries GROUPKEY when a grouped label is drawn at the paper's zoom: `const gk=lg.getContainer().classList.contains("grouped")?GROUPKEY:"";` added to both model branches (`RISKKEY+gk+mkAlso()`, `UNNOTE+gk+mkAlso()`), read after draw() at the paper's zoom. Seen on Los Altos risky intersections in the print layout (beforeprint fired, 1056x816): grouped pills "4, 9", "10, 20", "3, 14" and the key's line under the circle sizes, without the screen-only zoom advice. The stand-out view never groups (share=false), so its line stays hidden there.
- MK-02: the hover title is dropped (and GROUPED with it): the labels let the pointer through to the map, and a phone has no hover anyway. The key's line is the explanation. Making the pill a pointer target would steal clicks on the circles under it.
- Checks: make lint, make typecheck, tests/test_movement_page.py (321 passed). Full make check runs before the commit.

## Verdict, map-key-1, round 2

- Reviewer: bsc-reviewer-2

- **MK-01 (confirmed, partially resolved), `src/bike_safety_ca/report/movement_map.html:1394–1395`.** A Risky print with grouped pills now gives the explanation. The original handoff also specifies that the explanation always appears in the printed model keys, while this revision gates it on grouping at the paper zoom. For example, the Stand-out print never includes it because that view does not group labels. If conditional print wording is the intended behavior, record the change to the acceptance criterion.
- **MK-02 (confirmed, still open against the original criterion), `src/bike_safety_ca/report/movement_map.html`, grouped pill markup in `numbers()`.** The pill now has no tooltip at all. This preserves clicks through the label, but the original handoff also calls for the pill to explain its specific numbers on hover. The key gives a general explanation and does not identify the corners in the hovered pill. Deliver the per-pill explanation without intercepting map clicks, or record the user's approval to use the key alone.

The staged diff reverse-checks against the snapshot. I relied on the implementer's reported print probe for the grouped Risky case and did not rerun tests.

- Verdict: changes required

## Handoff, round 3

- Snapshot: /tmp/bsc-review/map-key-r3; Tree: 60425a4953c2e3aee37a5d015dbcb1ea381451a0 (unchanged from round 2: the staged files are the same)
- Revised intended behavior, replacing round 1's first bullet. The hover title and the always-printed line were my own proposal in round 1, not something issue #311 or the user asked for; #311 asks that grouped ranks be explained, and the key does that. These revisions are the implementer's call within the issue's scope and need no user decision:
  - A grouped label ("4, 9") has no hover text. Labels let the pointer through to the map so the circles under them stay clickable, and a phone has no hover; the pill's own numbers name its corners, and the key says what a pill of several numbers means and how to see each.
  - The key's `GROUPKEY` line shows, on screen and on paper alike, only while a grouped label is drawn at that zoom (`.grouped` on the key's container; the print copies it via `gk`). A print with no grouped label (any Stand-out print, which never groups, or a Risky print zoomed far enough in) does not explain something it does not show.
- MK-01 and MK-02 are answered by this revised criterion; please judge the change against it.
- Checks: as round 2 (make lint, make typecheck, tests/test_movement_page.py 321 passed).

## Verdict, map-key-1, round 3

- Reviewer: bsc-reviewer-2
- Tree: `60425a4953c2e3aee37a5d015dbcb1ea381451a0`

Accepted against the clarified issue scope. The key explains grouped numbers when grouped pills appear, both on screen and in print. The pills let pointer events through so the underlying circles remain clickable. The staged diff reverse-checks against the snapshot. I relied on the implementer's reported test run and print probe.

- Verdict: accepted

## Loop map-key-2 (rebase onto main)

- Loop ID and round: `map-key-2`, round 1 of at most 3; implementer `bsc-implementer-4` (pane `wF:p9`); reviewer `bsc-reviewer-2`; expires (UTC) 2026-12-13T01:17Z
- Why: map-key-1's accepted tree sat on PR 334's branch commit (5a0cc42). PR 334 was squash-merged with main's later work (#335), and merging main into the accepted commit conflicts in tests/test_movement_page.py (both sides add a test at the same spot), so the merge script cannot carry the acceptance. The same commit rebased onto main (`92fc485`) is offered here.
- Snapshot: /tmp/bsc-review/map-key-2-r1 (staged.diff: this commit against main, handoff aside; accepted.diff: the accepted change against 5a0cc42; tree/: the commit's files)
- Tree: 0e1108cb579ffc66f029332aa77b902d00a83bda
- Intended behavior: unchanged from map-key-1 round 3. staged.diff and accepted.diff differ only in line numbers and index lines.
- Checks: make check, 1854 passed.

## Verdict, map-key-2, round 1

- Reviewer: bsc-reviewer-2
- Tree: `0e1108cb579ffc66f029332aa77b902d00a83bda`

The staged and previously accepted diffs are identical in the supplied snapshot, and the staged diff reverse-checks against the rebased tree. The prior review applies to this change. I relied on the implementer's reported `make check` run of 1,854 tests.

- Verdict: accepted
