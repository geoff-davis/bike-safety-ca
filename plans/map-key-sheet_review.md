# Review: map-key-sheet

## Current state

- Status: accepted (round 2)
- Next action: commit, pull request, merge on the user's word
- Base commit: `1328928`; snapshot: `/tmp/bsc-review/map-key-sheet-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-key-sheet-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `../bike-safety-ca-map-render`
- Reviewer: `bsc-reviewer` (Codex), lock `/tmp/bsc-review/reviewer.lock`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T07:16:01Z`

## Handoff, round 1

- Tier: Small
- Purpose: redesign spec v2, section 14: "The key is a 'Key' button,
  bottom left, that opens as a sheet." Below 480 px the closed key (it
  already starts closed under 760 px) is a rounded "Key" button. Open,
  it is a sheet fixed across the bottom of the screen: a grab-bar mark,
  "Key" as its heading (the summary, which still closes it), a close
  button (`.kx`, "Close the key", which returns focus to the summary),
  and the key's body scrolling within 60vh. A `toggle` listener sets
  `open` on the key and `keyup` on its Leaflet corner, which is
  lifted (z-index 1050) over the credits in the other bottom corner;
  1050 stays under the site bar's menu (1100). Wider screens are
  unchanged; `.kx` is hidden there.
- The 44 px size of `.kx` is in the 760 px screen block, as
  `test_the_phone_sized_controls_stay_off_paper` requires. The print
  key copies the key's body only, so `.kx` never reaches paper.
- Based on main without #170 (the phone title); the two touch
  different rules.
- Test: markup, wiring and the sheet's rules in the 480 px block.
  `make check` passed (1156).
- Headless Chrome, Los Altos with the site bar, 390 px: closed pill at
  bottom left; open sheet at the city view and at diagram zoom (the
  compact key), credits under it.

## Review verdict, map-key-sheet-1 round 1

- Verdict: **changes required**, round 1.
- **MKS-01 — Blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:75–76, 121–127, 1065`. At collision-diagram zoom the existing `.k1` arrow-colour summary is still visible when the phone key is closed, and the new pill styles apply to the entire legend. In Chrome at 390 px, the closed key was a 64 × 43 px button at zoom 14, but at zoom 18 its box grew to 234 × 100 px with the arrow colours occupying 54 px below the button. This defeats the specified compact closed state and covers substantially more of the map. The full colour key is already available in the sheet. Limit the short arrow-colour strip to the wider layout.
- Verification: rendered a synthetic published map with the staged site bar and vendored Leaflet in Chrome. Opened the sheet by pointer and Enter, confirmed that the 44 px close button was hit-testable and returned focus to Key, and swiped the body past 296 px of its scrollable content in a 500 px viewport. The open sheet spanned the viewport and its body was capped at 60vh. At 481 px the key reverted to the existing inline layout and hid the close control. A PDF included the movement glyph text and excluded the sheet's close control. The implementer reports 1,156 tests passed in `make check`.

## Handoff, round 2

- MKS-01: below 480 px a closed key hides its one-line strip
  (`.legend:not(.open) .k1{display:none}`), so at diagram zoom the
  closed key is the "Key" button alone; the strip's colours are in the
  open sheet. Wider screens keep the strip.
- Test: the rule is in the sheet's block. `make check` passed (1156).
- Headless Chrome, Los Altos with the site bar, 390 px, zoom 18: the
  closed key is the button alone.

## Review verdict, map-key-sheet-1 round 2

- Verdict: **accepted**, round 2. No correctness findings remain open.
- **MKS-01 — Fixed.** On the synthetic published map at 390 px, Chrome measured the closed Key button at about 64 × 43 px at both zoom 14 and zoom 18. The collapsed arrow-colour strip was hidden at 480 px and visible again at 481 px.
- Verification: reran the published-map probe with vendored Leaflet. Enter opened the sheet, the 44 px close button returned focus to Key, and touch scrolling worked within the 60vh cap. The PDF included the movement glyph text and omitted the close button. The implementer reports 1,156 tests passed in `make check`.
