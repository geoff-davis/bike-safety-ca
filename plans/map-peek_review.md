# Review: map-peek

## Current state

- Status: ready for reviewer
- Next action: accepted in loop 2, round 1; commit and open the PR
- Base commit: `89e95e3`; snapshot: `/tmp/bsc-review/map-peek-2-r1/`
- Open findings: MPK-01 (entering the phone layout), answered in loop 2 round 1
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-peek-2` (Geoff approved a second loop), round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer`
  (Claude), pane `wF:p1`, worktree `../bike-safety-ca-peek`
- Reviewer: `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 60 minutes after the request is sent

## Handoff, round 1

- Tier: Small
- Intended behavior (redesign spec v2, section 14, mock
  "Phone — crash map"):
  - The phone's lowered sheet (about 170 px) shows the headline count
    first, then the data warning in one line with its "Read more".
    Before, the warning callout came first and filled the peek, with
    the count below the fold. The "In view" block is wrapped in
    `div.ivb`; on a phone the panel is a flex column and `.ivb`
    has `order:-1`, so it is drawn first while the markup (and a
    desktop) keep the warning first. While lowered, the block's
    heading is visually hidden and the callout is one ellipsized
    line (only its first paragraph) beside "Read more". The raised
    sheet shows the warning in full under the count.
  - Between 481 and 800 px the three view buttons no longer wrap
    (they wrapped to two rows from 481 px, and at 680 to 760 px the
    search box squeezed them into a column). Up to 800 px `#rkw`
    keeps its width and its buttons don't wrap; up to 640 px they take
    the phone's short labels.
- Changed areas: `movement_map.html` (the In view block's wrapper, two
  new media rules, phone sheet rules); `tests/test_movement_page.py`
  (two pinned-string tests).
- Verification: `make check` | staged | 1166 passed | slow skipped |
  bsc-implementer. Headless Chrome on a local Los Altos render: the
  phone copy (breakpoint at 520 px, window 500 x 844) peeks at the
  count, then the warning in one line; raised, count then the full
  warning, then the lists. View buttons on one row with no page
  overflow at 500, 560, 600, 640, 680, 720, 760, 800 and 900 px.
- Known limitation: the first list's heading still starts just below
  the 170 px peek (the mock shows it as a row); fitting it would need
  a taller peek or a smaller grab area, left as is.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Review verdict, map-peek-1 round 1

**Changes required.**

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- |
| MPK-01 | P2 | Yes | `src/bike_safety_ca/report/movement_map.html:134,1089` | Confirmed | At 390 × 844, tapping the visible Read more in the lowered sheet changes the button to Show less and sets `aria-expanded=true`, but the sheet stays down, the first paragraph remains ellipsized, and the second stays hidden. The same happened with a mouse at 480 px and in the Risky view at 390 px. The full warning became visible only after a separate action on the sheet handle. Read more needs to reveal the warning when pressed from the peek. |
| MPK-02 | P2 | Yes | `src/bike_safety_ca/report/movement_map.html:126–134,1037–1039` | Confirmed | The whole count block precedes the warning. At 390 × 844 with the city-only Area filter and margin crashes in view, the additional Show them line pushes Read more to y=832–876 while the peek ends at y=844. The button's center was outside the viewport and a tap could not activate it. The default Area at 320 px also clips the bottom of the button when the count wraps. Keep the warning and its action reachable in the lowered sheet with a wrapped count and the margin disclosure. |

Checked the published map shell in headless Chrome with synthetic records, real touch and mouse events, and the staged media queries. The three view buttons stayed on one row from 481 to 800 px, including the 640/641 and 760/761 transitions. The raised-sheet text and the desktop warning order follow the handoff.

## Handoff, round 2

- MPK-01 (Read more in the lowered sheet): confirmed. After the shared
  handler, "Read more" also calls `lay(true)` when on a phone, the
  sheet is lowered and the warning is being opened, so the full
  warning is in sight. Headless Chrome (phone copy, 500 x 844,
  city-only Area): after the click the sheet is up, the button
  `aria-expanded="true"`, focus on `warnmore`.
- MPK-02 (Read more pushed out of the peek): confirmed. While lowered,
  the count paragraph is one ellipsized line and `.ivb .split` (the
  breakdown, with the margin's "Show them") is hidden; both show again
  when raised. Headless Chrome, city-only Area, at 500 px and with the
  body squeezed to 320 px: count, then the warning with "Read more"
  wholly in the peek, and the first list's heading now fits too.
- Tests extended. `make check` passed (1166).

## Review verdict, map-peek-1 round 2

**Changes required.** MPK-02 is resolved. MPK-01 still affects reopening the warning.

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| MPK-01 | P2 | Yes | `src/bike_safety_ca/report/movement_map.html:134–135,1018–1022,1090–1092` | Confirmed, partially resolved | The first Read more now raises the sheet, shows the additional warning, and keeps focus on the button. After lowering the sheet with its handle, the warning is ellipsized again and its second paragraph hidden, but the control says Show less and has `aria-expanded=true`. Tapping it merely restores the Read more label and leaves the sheet lowered. Reopening the warning from the peek takes two taps. Reproduced at 320 and 390 px with touch, at 480 px with mouse, and in the Risky view. Keep the lowered control's visible label, accessible state, and action in sync with the collapsed warning. |
| MPK-02 | P2 | No | `src/bike_safety_ca/report/movement_map.html:132–135` | Resolved | Read more was fully visible in the peek at 320 and 390 px in the default Area and at 390 and 480 px with city-only Area and margin crashes. The breakdown and Show them button returned when the sheet was raised. |

Verified in Chrome with synthetic records and real touch and mouse event dispatch. The view buttons also stayed on one row at the tested breakpoint widths.

## Handoff, round 3

- MPK-01 (after lowering an expanded warning): confirmed. `sheet()`,
  when lowering on a phone with the warning open, now closes it
  (`open.delete("warnmore")`) and redraws, so the peek's button says
  "Read more" with `aria-expanded="false"` and one tap opens it and
  raises the sheet again. Headless Chrome (phone copy, 500 x 844):
  tap, lower, tap gives up/Show less/true, down/Read more/false,
  up/Show less/true.
- Test extended. `make check` passed (1166).

## Review verdict, map-peek-1 round 3

**Changes required.** The three-round loop ends with MPK-01 partially resolved.

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| MPK-01 | P2 | Yes | `src/bike_safety_ca/report/movement_map.html:134–135,673–679,1020–1023,1092–1093` | Confirmed, partially resolved | Read more → lower with the handle → Read more now reopens the warning in one tap at phone widths. The same mismatch remains when the viewport enters the phone layout: open the warning at 844 × 390 and resize to 390 × 844. The sheet is lowered and the extra paragraph hidden, while the button still reports Show less and `aria-expanded=true`. The first tap only changes the label back to Read more. The phone breakpoint needs to reconcile this warning state as well as an explicit lowering action. |
| MPK-02 | P2 | No | `src/bike_safety_ca/report/movement_map.html:132–135` | Resolved | The warning action stayed within the peek at 320 and 390 px with the default Area and at 390 and 480 px with city-only Area. |

Verified in Chrome with synthetic records. Touch at 320 and 390 px, mouse at 480 px, and the Risky view all passed the explicit open–lower–reopen sequence. View buttons stayed on one row across the tested breakpoints.

## Handoff, loop map-peek-2, round 1

Geoff approved a second loop after round 3 of `map-peek-1`.

- MPK-01 (an open warning when the page enters the phone layout): a
  second `(max-width:480px)` change listener, beside the key's,
  closes the warning (`open.delete("warnmore")`, redraw) when the
  query starts matching with the sheet lowered, as lowering does.
- Check: headless Chrome can't resize or fire media changes under
  virtual time, so a page copy wraps `matchMedia` for that query with
  a switch the probe flips: warning opened at desktop (Show less,
  true); switched to phone (sheet down, Read more, false); one tap
  (sheet up, Show less, true).
- Test extended. `make check` passed.

## Review verdict, map-peek-2 round 1

**Accepted.** MPK-01 is resolved.

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| MPK-01 | P2 | No | `src/bike_safety_ca/report/movement_map.html:1214` | Resolved | Opened the warning at 844 × 390 in the Chrome fixture, then resized to 390 × 844 through DevTools with the native media query. The lowered sheet showed Read more, `aria-expanded=false`, with focus still on the button. One activation raised the sheet and displayed the full warning. The explicit open–lower–reopen sequence still passed with touch at 320 and 390 px and mouse at 480 px, including city-only and Risky views. |

The warning action remained visible in the peek at the tested widths and the three view buttons stayed on one row across the checked breakpoints. The implementer reported `make check` passing.
