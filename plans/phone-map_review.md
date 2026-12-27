# Review: phone-map

## Current state

- Status: complete, accepted in round 2
- Next action: pull request, held until the user says to merge
- Base commit: `733e944` (origin/main, with #556 taken in); snapshot: `/tmp/bsc-review/phone-map-r2/`
- Open findings: none
- Decisions needed from the user: none (the user asked for the pull request; it is not to be merged until the user says)

## Loop

- Loop ID and round: `phone-map-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-phone-map`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-27T05:38:54Z

## Handoff, round 1

- Tree: `1bb550fc082e956e16a752cbd485687ddef49586`
- Tier: Standard
- Intended behavior, up to 760 px wide only, unless said otherwise:
  1. A button gives the map the whole screen (`body.maxed`); the same button or Escape puts all back. Escape first closes
     what is open (a pop-up, the key, the raised sheet).
  2. Up to 480 px the lists' sheet has a third, smallest place: its handle and one line (`sheet-min`). Reached by a drag, a tap,
     the arrow keys, or the button at its corner. The focus never stays in its hidden rows.
  3. Search, Copy link and Print wait behind one button, open when the address has `find=`. The marks of Layers move into the map's own
     layers button.
  4. These choices last for the visit (session storage), are not in the address, and never apply on a wider screen.
  5. Up to 480 px the view names fit in one row in any language; the room beside each name gives way first.
  6. Any width: a corner on both the biking and walking lists has a second border. That border is now drawn only with its own circle. Before, on
     a map that draws the first 10 at first, the others showed as empty circles. "Both: N" shows all N.
  7. Any width: the background box is a button on a map under 500 px wide, and the "Top 10 / All" bar no longer sits under other controls.
- Changed areas: `report/movement_map.html`, `report/words/fi.json`, `docs/guide.md`, `tests/test_phone_map.py` (new), `tests/test_movement_page.py`
  (three tests held exact markup that this changes on purpose).
- It touches the same template as #556, now on main: this tree has both, joined without conflicts, and was checked together.
- Verification on this tree: `make check` exit 0 (2,980 passed, 1 skipped, the slow ones deselected). In Chrome, on pages already drawn with this template
  merged in (Oakland and Menlo Park, both maps; not a full redraw): every control at 360x740 and 412x860, 740x360 and 760x900; second borders in
  8 views; 24 ways over by the biking/walking switch; no script errors.
  AGENTS.md's three cases: phone width (390 px, also 360 and 412); print from the usual page, the lowered sheet and the whole screen, both maps, 2 whole
  pages each; a shared link to a crash (at a corner and mid-block; plain, with a framing, sheet at its handle, whole screen on): 32 of 32 open whole
  with the cross in reach. That last check found a card cut off at the top with the whole screen on: fixed (`fit`), with a test that fails on the old code.
  A pop-up open while going in and out of the whole screen stays whole: 36 of 36.
- Condition inventory:

  | Condition | Test or probe | Result |
  | --- | --- | --- |
  | tray open, closed, kept, asked for by `find=` | `test_search_copy_link_and_print_...` | caught |
  | three places of the sheet, up and down | `test_the_sheet_has_a_smallest_place_...` | caught |
  | focus in rows that get hidden | `test_the_smallest_sheet_never_keeps_...` | caught |
  | whole screen on, off, Escape, kept, wide screen, `find=` | `test_a_button_gives_the_map_...` | caught |
  | pop-up open as the map takes a new size | `test_the_whole_screen_does_not_move_...`, browser | caught |
  | border with and without its circle, calm or not, 390 and 1200 px, both lists | `test_a_second_border_...` | caught |
  | long view names | `test_long_view_names_...` (the rules), browser with Finnish names | caught |

- Settled decisions (do not re-report): the header is 22% of the screen at 360 px, over the 20% aimed for, which is accepted; with Finnish names Filters takes a
  line of its own among the recorded crashes; choices are not in the address.
- Known limitations and out of scope: no real page in Finnish or of a place outside California was looked at (Finnish names were put into Oakland's page).

## Verdict, phone-map-1, round 1

- Tree: 1bb550fc082e956e16a752cbd485687ddef49586
- PM-01 (confirmed, blocking) — movement_map.html:1353, 2074–2083, 2318. In full screen, open Key and press Escape. The document handler returns while details is open and nothing closes it. Likewise, raise the sheet and focus a list row instead of the grab button. Repeated Escape leaves the sheet raised and full screen active. In the Node harness, two handle taps after entering full screen followed by two document Escapes left both classes set. Close the open key or raised sheet on the first Escape from within it and allow the next Escape to exit.
- PM-02 (confirmed, blocking) — movement_map.html:2371–2374. At 390 px, zoom 14, in the 16-corner calm fixture, enable Both on Risky and switch directly to Stand-out. Both remains pressed with a count of 4, but only 2 shared circles are drawn. I measured 12 circles including 4 shared before changing views and 10 including 2 shared afterward. The boolean guard retains the old view's marker set. Refresh the set and trim when the view changes or reset Both consistently.
- PM-03 (confirmed, blocking) — movement_map.html:1331–1338, 2315. Start with mapsheet=min, enter full screen, tap the handle once to peek, then exit with Escape. The normal sheet returns at peek while storage still says min, so reload changes it back. The temporary full-screen step clears atHandle. Preserve the ordinary preference separately while using peeked.
- PM-04 (confirmed by source, accessibility regression) — movement_map.html:209, 2075–2076. Open Key at 390 px with the sheet at peek. The new gmin button remains focusable below the key overlay because the modal makes only panel, grab and attribution inert. Include gmin in that same inert handling so Tab cannot land behind the open key.
- All 14 tests in tests/test_phone_map.py passed serially. I ran additional synthetic Node checks for PM-01 through PM-03. I did not run Chrome or the full suite. The PR-only hold remains in effect.
- Verdict: changes required

## Handoff, round 2

- Tree: `4c2ae1351fd36e5ca674148bee77d60d36397fc0`
- All four findings confirmed and fixed; each has a test that fails on round 1's template.
  - PM-01: with the whole screen on, Escape now closes the open key (focus to its line), else lowers the raised sheet, else closes a pop-up, else leaves the whole screen.
    `test_escape_puts_away_the_raised_sheet_or_the_key_before_the_whole_screen`.
  - PM-02: the set of circles drawn for "Both" is kept with its view (`alsoFor`) and made again when the view changes. `test_a_second_border_...` now also goes over
    to the other list and back with "Both" on.
  - PM-03: on the whole-screen map only `peeked` changes; `atHandle` (the remembered place) is left alone. `test_the_whole_screen_leaves_the_sheets_own_place_alone`.
  - PM-04: `gmin` is inert with the panel and the handle, and freed with them, in both places. `test_the_open_key_keeps_the_keyboard_...`;
    the exact line in `test_movement_page.py` follows it.
- Verification: `make lint`, `make typecheck` pass; tests/test_phone_map.py, test_movement_page.py, test_walking_map.py, test_map_languages.py pass. In Chrome, on real Oakland pages, both maps,
  390 and 360 px: the four findings' steps by real key presses, second borders in 8 views, going in and out of the whole screen with a card open; 0 bad, no script errors.

## Verdict, phone-map-1, round 2

- Tree: 4c2ae1351fd36e5ca674148bee77d60d36397fc0
- PM-01 and PM-03 resolved. Escape closes the key or lowers the raised sheet before leaving full screen. Temporary sheet changes preserve the saved position.
- PM-02 resolved. Both now rebuilds the shared marker set when changing lists. The 390 px fixture shows all four shared circles on each list and on return.
- PM-04 resolved. Both paths that set or clear the sheet's inert state include the minimize button. No blocking findings remain.
- 38 focused tests passed serially in test_phone_map.py and test_movement_page.py. The reverse diff check passed excluding the handoff. I did not rerun Chrome or the full suite. The PR-only hold remains in effect.
- Verdict: accepted
