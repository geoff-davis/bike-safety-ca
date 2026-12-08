# Review: phone-fit

## Current state

- Status: complete
- Next action: commit and open the PR (accepted in round 1)
- Base commit: `a828e6c`; snapshot: `/tmp/bsc-review/phone-fit-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `phone-fit-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-phone-fit`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T21:12Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria (issues #192 and #193, from visual
  QA of `main`; the user approved handing them over; one branch because both
  are the phone rules in `site/style.css`):
  - #192: in a city page's stat cards at phone width (`@media (max-width:
    480px)`), a four-digit count ran into its label, because the count's
    `min-width: 2.5ch` replaced the flex item's automatic minimum and let it
    shrink below its text. Now the count does not shrink (`flex: none`) and is
    at least `5ch` wide, so the gap stays at the `.75rem` flex gap and the
    labels of the three cards start at the same x for counts up to "9,999".
  - #193: in the stacked corner lists at phone width, the count cells
    (`td.n`, `white-space: nowrap` from the desktop rule) could not wrap, so a
    row with longer figures (San Francisco's "Typical for a corner like it
    about 10.2") ran past the column: 4 px of sideways scroll at 390 px, and
    55-74 px on every city page at 320 px. Now `table.corners tbody td.n`
    wraps inside the phone block. The selector carries `.n` so it outranks the
    desktop `table.corners td.n` rule.
- Changed areas: `src/bike_safety_ca/site/style.css` (phone block only; desktop
  untouched), `tests/test_site.py` (one test that the two rules are in the
  phone block).
- Pattern inventory: the only `min-width` on a flex count is `.cards .card b`;
  the only `nowrap` cells inside the stacked phone tables are `table.corners
  td.n` (`table.index` already resets its `nowrap` at 640 px).
- Verification:

  | Command | Revision | Result | Run by |
  | --- | --- | --- | --- |
  | `make check` | staged | 1180 passed | implementer |
  | site built from the staged tree with the real config into a scratch folder; headless Chrome at 390 and 320 px on all 22 city pages: `scrollWidth - clientWidth`, and for each stat card the gap between count and label and the label's x | staged | sideways scroll 0 on every page at both widths (base: SF 4 px at 390, 55-74 px on every page at 320); gap 12 px and label x the same in all three cards on every page (base: label x varied 84-100) | implementer |
  | same pages screenshotted: SF stat cards at 390, both SF corner lists at 320 | staged | count and label apart; rows wrap inside the column | implementer |

- Settled decisions (do not re-report): one branch for both issues; the count
  column is fixed at a minimum of 5ch rather than stacking the count over its
  label; a count over "9,999" just widens its own card's count.
- Known limitations and out of scope: desktop and tablet layouts unchanged;
  the hidden `thead` of a stacked table still lays out wide but is clipped and
  adds no scroll.

## Review verdict, phone-fit-1 round 1

**Accepted.** No blocking findings.

Chrome verified the staged stylesheet with synthetic city cards and both corner-table shapes, including the typical-count label. At 320, 360, 390 and 480 px the labels lined up, the card gap was 12 px, the 9,999 count stayed clear of its label, and the tables wrapped without page overflow. The original stylesheet reproduced 74 px of overflow at 320 px and 4 px at 390 px with the same fixture. Measurements matched on both stylesheets at 481 and 760 px. The implementer reported `make check` passing.
