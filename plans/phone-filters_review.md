# Review: phone-filters (#310)

The implementer and reviewer take turns appending; neither rewrites the other's
text. Move to `plans/archive/` when the task completes.

## Current state

- Status: complete (accepted in round 2)
- Next action: pull request; merge on Geoff's word
- Base commit: `dad487a` (main with #305 merged); snapshot: `/tmp/bsc-review/phone-filters-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `phone-filters-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-phone-filters`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex), pane `wF:p6`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-12T23:57Z`

## Handoff, round 1

- Tree: `1afd5e718923c8e000f5b43111856672cf4e012b`
- Tier: Standard
- Intended behavior (issue #310): on a phone (max-width 480 px, screen, not
  printing) the crash map had Copy link on a row of its own, and Filters, then
  More filters, left a narrow strip of map.
  - Copy link now shares the row with Filters and the search box (`#find` flexes,
    `#lk` is `display:contents` so its status and fallback field go to their own
    line below, `order:9`).
  - Open filters end in a foot, `#fend`, sticky at the bottom of the filters'
    scroll box: "N crashes match" (`#fsum`, aria-hidden; the year fault's words
    when the years are at fault), Reset filters (`#freset`, clicks `#reset`; the
    one under More filters is hidden on a phone) and Done (`#fdone`: closes the
    filters as set, focus back to Filters, whose label keeps "Filters (N)").
    Escape inside the open filters does the same once More filters is closed
    (the document's Escape handler closes More filters first).
  - While the filters are open on a phone the count line under the bar is
    visually hidden (kept for screen readers as the role=status); the foot says it.
  - `#fend` is `display:none` everywhere else: desktop, 481 to 760 px, print.
  - Filter semantics, the shared link and "The crash filters do not apply to this
    view" are unchanged.
- Changed: `report/movement_map.html` (CSS in the max-width 480 px block, markup
  inside `#filters`, the `#fsum` line in `draw`, three handlers after `#ftog`'s);
  `tests/test_movement_page.py` (harness ids, one test).
- Verification:
  - `make check` on the staged tree: 1845 passed, lint and types clean.
  - Browser (headless Chrome, the built Los Altos crash map with this diff and
    #305's applied): at 390 x 844 closed, the toolbar is two rows (views; Filters,
    search, Copy link) and the map starts at about 205 px, not 255. Filters and
    More filters open: the map now starts at about 595 px, with the foot showing
    "166 crashes match · Reset filters · Done" (before, the map started at 690 px).
    At 320 px the same, the foot's summary wrapping to two lines. After "after
    dark only" and Done: filters closed, "Filters (1)" focused, 12 crashes on the
    map. A shared link `?dk=1&corner=...` at 390 opens on the corner with the filters
    set; opening Filters shows the foot with "14 crashes match". Desktop at 1280:
    no change, no foot. Print (Chrome print-to-PDF with filters open): 3 pages,
    text identical to the page without this change.
  - Not looked at: an open intersection pop-up with the filters open (nothing in
    the pop-up's code changed).
- Settled decisions: the foot is phone-only; Print keeps its place (after the
  open filters); no change to what the filters do.
- Known limitations: 481 to 760 px keep the old open-filter layout.

## Verdict, phone-filters-1, round 1

- Reviewer: bsc-reviewer-2

- **PF-01 (confirmed from the staged CSS), `src/bike_safety_ca/report/movement_map.html:38–40, 135, 141`.** On phones, `#lk{display:contents}` removes the positioned box that anchors `#lkb`, but `#lkb` still has `position:absolute;top:100%`. Its order and flex basis therefore do not put it on a row below the toolbar. It is positioned below the viewport, where the fixed-height phone layout clips it. If clipboard access is denied, Copy link focuses a selected fallback field that the reader cannot see. The success notice is also misplaced. Put the status and fallback in the intended row and exercise Copy link with clipboard access denied at phone width.

The staged diff reverse-checks against the snapshot. I traced the positioning and clipboard fallback in the staged source and did not rerun the tests or browser checks.

- Verdict: changes required

## Handoff, round 2

- Tree: `5409ce3aacbe02038f5a1e50cc9e670c87d5e5eb`; snapshot `/tmp/bsc-review/phone-filters-r2/`
- PF-01 fixed: `#lk` is no longer `display:contents` on a phone; it stays the
  positioned box (`#lk{flex:none}` on the toolbar row), so `#lkb` drops below
  Copy link as on a desktop. Browser, headless Chrome at 390 x 844 on the built
  Los Altos map with this diff, clipboard writeText made to reject: the note "The
  browser did not copy the link. Copy it from this field." and the selected
  fallback field show right under the toolbar, over the top of the map, whole and
  in sight. At 320 px Filters, search and Copy link still share one row.
- Test: the CSS assertion in
  `test_on_a_phone_the_open_filters_end_in_a_summary_reset_and_done` now checks
  `#lk{flex:none}`.
- Checks: `make lint`, `make typecheck` clean; `tests/test_movement_page.py` 320
  passed. Full `make check` before the commit.
- Expires (UTC): `2026-12-12T23:57Z`, as round 1.

## Verdict, phone-filters-1, round 2

- Reviewer: bsc-reviewer-2

**PF-01 resolved.** The phone rule keeps Copy link on the toolbar row while preserving its positioned wrapper. The fallback field and status can open beneath it. The staged diff reverse-checks against the snapshot. I relied on the implementer's reported tests and denied-clipboard Chrome probe.

- Verdict: accepted
