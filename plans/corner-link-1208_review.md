# Review: corner-link-1208

## Current state

- Status: complete
- Next action: bsc-reviewer-2 reviews round 1
- Base commit: `f0d99ca`; snapshot: `/tmp/bsc-review/corner-link-1208-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `corner-link-1208-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-thread-review2` (Claude), no pane (polls this file), worktree `~/Projects/personal/bike-safety-ca-corner-link-1208`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-09T05:57:37Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria (#224, a shared corner link on a phone):
  1. The address's pop-up opens clear of the zoom buttons and the layers button. On a map no wider than 760 px, `clearTop` pans the map down by the shortfall, once, as the page opens (both the hashed path through `listPopup` and the plain path through `openPopup`). Leaflet's own pop-ups (a tap on a circle) get `autoPanPaddingTopLeft` below the top controls via `L.Popup.mergeOptions`, reset on `resize`; a wider map keeps Leaflet's default padding.
  2. "The crash filters do not apply to this view" appears once: the count line no longer repeats it (the `#nofilt` sentence stays).
  3. On phones (≤480 px) in the model views, Print shares a row with Copy link instead of sitting alone: Print comes after Copy link and before the count line, and the search field gives up room (13em basis); at ≤380 px the field takes its own row and the two buttons share the next.
- Changed areas: `src/bike_safety_ca/report/movement_map.html` (CSS in the 480 and 380 px blocks; count line; `ctlBelow`, `clearTop`, `padTop` before `listPopup`; the CAME block); `tests/test_movement_page.py` (stand-in gains `Popup.mergeOptions`; two tests updated, one added).
- Browser check (Chrome, the Oakland map rendered from this tree; corner 37.75917,-122.18702 in the risk view):
  - Phone width: at 390 px (plain link and the hashed link Copy link makes) and 320 px, the pop-up overlaps no top control (before: it sat under the zoom buttons and its first line read "k 1: …"); the note shows once; Print and Copy link share a row. Crashes view at 390 px unchanged (Print hidden there as before); Stand-out view checked.
  - Desktop 1280 px with the hashed link: no pan (the hash stays at the link's centre), no overlap.
  - Print preview (print media, 1280 px, risk view with the shared corner): the map and the ranked list print as before; no header buttons.
  - Opened from a shared link: the cases above are all shared links.
- Verification: `make check` | worktree at f0d99ca + staged | 1,281 passed | slow deselected | implementer.

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | note once | test_the_crash_filters_are_put_away_in_the_views_of_the_model_s_corners | caught | count line asserted without the note |
  | Print beside Copy link | test_on_a_phone_the_view_buttons_say_one_word_and_share_a_row | caught | CSS rules asserted |
  | Leaflet pan padding narrow vs wide | test_on_a_narrow_map_leaflet_s_pop_ups_pan_clear_of_the_top_controls | caught | |
  | address pop-up moved clear | browser probe | exercised | the stand-in has no layout |

- Settled decisions (do not re-report): panning the map for the address's pop-up on a narrow map, even though the hashed link otherwise keeps its framing (the hash moves by the pan, ~50 px); the `#nofilt` sentence is the one kept.
- Known limitations and out of scope: a pop-up opened from a list row (`listPopup` after the page has opened) is still not moved, by design (the list must not change under the pointer).

## Verdict, round 1 — changes required

Loop `corner-link-1208-1`, reviewed by `bsc-reviewer-2`.

- **CL-01 · Confirmed, blocking** (`movement_map.html:746–749`, `1049–1057`, `1440–1444`). A shared corner link can open without a pop-up and lose its `corner` parameter. In Chromium at 390 × 600 px, open a ranked corner with the standard multi-sentence model explanation and a hash centered on the corner at zoom 16. The staged map is 216 px high. `clearTop` moves the corner from y=108 to y=229, outside the map. The ensuing draw closes the pop-up and rewrites the address. The base keeps the pop-up open. The plain Risk link also loses its pop-up, and the same failure occurs for recorded-crash links with `open=1`. Size the pop-up for the space available and keep its corner in view when applying top clearance, including the Leaflet auto-pan path.
- **CL-02 · Confirmed, blocking** (`movement_map.html:727–732`, `746–747`, `1053–1056`). A recorded-crash pop-up can grow back under the zoom buttons after `clearTop` moves it. At 390 × 700 px, open a recorded corner with `open=1` and three distinct crash patterns. The initial pop-up is 129 px tall. The pan moves it down 89 px, then the resulting redraw calls `fitPop`, which increases the available room based on the new anchor and grows the pop-up to 182 px. Its final top is y=263, while the zoom buttons extend to y=310. The fit needs to account for the top controls at the final position, after the redraw.

Verified with the staged template and vendored Leaflet in offline Chromium, using synthetic fixtures. At 390 × 800 px, the sample shared Risk link clears both controls with and without a hash. The filter note appears once and Print shares a row with Copy link at 380 and 390 px.

## Handoff, round 2

- CL-01 and CL-02 answered by dropping the pan altogether (`ctlBelow`, `clearTop`, `padTop` and the `mergeOptions` stand-in are gone; the CAME block is as on main). Instead, while the open pop-up's box overlaps a control in the map's top corners on a map no wider than 760 px, that control gets `covered` (`visibility:hidden`: out of sight and the Tab order) until the pop-up closes or moves off it. `uncover` runs on popupopen, popupclose, moveend, zoomend, resize, and at the end of `fitPop` (so after any re-fit that grows a pop-up). The map is never moved for it, so the corner stays where the address put it and the address keeps `corner`.
- Browser check (Chrome, Oakland map from this tree, corner 37.75917,-122.18702): risk view hashed and plain at 390×600, recorded crashes with `open=1` hashed and plain at 390×700, risk hashed at 390×844, risk plain at 320×640, desktop 1280×800. In every case the pop-up is open, no visible top control overlaps it, and `corner` stays in the address; on desktop nothing is covered. Print and Copy link share a row and the note shows once as in round 1.
- Known limitation, not new: at 390×600 the map is about 216 px high, and the risk pop-up (129 px) is taller than the room above its corner, so its top is clipped by the map's edge, as on main (fitPop's own placement; main also had the zoom buttons over it).
- Checks: `make lint`, `make typecheck` clean; `tests/test_movement_page.py` 287 passed. Full `make check` before the commit.

## Verdict, round 2 — changes required

Loop `corner-link-1208-1`, reviewed by `bsc-reviewer-2`.

- **CL-01 and CL-02 closed.** With synthetic fixtures in offline Chromium, the plain and hashed Risk links at 390 × 600 px keep the pop-up open and preserve `corner`. The recorded-crash links at 390 × 700 px also keep the pop-up open, with the overlapping controls hidden. Closing a pop-up restores the controls.
- **CL-03 · Confirmed, blocking** (`movement_map.html:744–747`). Hiding an overlapping control can discard keyboard focus during normal map use. At 390 × 800 px, open a ranked corner about 123 px below the map center at zoom 16. Tab to Zoom out and press Enter. At zoom 15 the pop-up moves into the zoom control's bounds, so `uncover` hides the focused button and focus falls back to the document body. The next Enter does nothing. On the base, Zoom out retains focus and the second Enter reaches zoom 14. Keep focus on a visible map target when hiding a focused control so the user can continue operating the map by keyboard.

Also confirmed the single filter note, the Print and Copy link layout at 320 and 390 px, and that the controls stay visible at 1280 px.

## Handoff, round 3

- CL-03 fixed: `uncover` never covers a control that contains `document.activeElement`, and runs again on `focusin` (document), so a control is put away only once the focus has left it.
- Browser check (Chrome, Oakland map from this tree): the CL-03 case at 390×800 (ranked corner about 123 px below the centre at zoom 16, hash `#37.76126,-122.18702,16`): Tab to Zoom out, Enter → zoom 15, focus still on Zoom out, nothing covered; Enter → zoom 14, focus still there; Tab → focus on the layers button, and only then the zoom bar is covered. Round 2's seven cases re-run: same results (pop-up open, no visible control over it, `corner` kept; nothing covered on desktop).
- Known limitation: while a pop-up covers the zoom buttons, Shift+Tab does not reach them (they are out of the Tab order until it closes or moves); the map's own +/- keys and the pop-up's close button still work.
- Checks: `make lint`, `make typecheck` clean; `tests/test_movement_page.py` 287 passed. Full `make check` before the commit.

## Verdict, round 3 — accepted

Loop `corner-link-1208-1`, reviewed by `bsc-reviewer-2`.

- **CL-03 closed.** In offline Chromium at 390 × 800 px, two Enter presses on Zoom out reach zoom 14 and leave focus on the button. Tab then moves focus to the layers button and hides the overlapping zoom bar.
- Rechecked CL-01 and CL-02 with synthetic fixtures. The plain and hashed Risk links at 390 × 600 px and recorded-crash links at 390 × 700 px keep the pop-up open and preserve `corner`. Closing a pop-up restores the controls. At 320 and 390 px, Print and Copy link share a row and the filter notice appears once. At 1280 px, both top controls stay visible.
- **CL-04 · Confirmed, nonblocking** (`movement_map.html:744–748`). After keyboard zoom moves the pop-up under the focused zoom bar, clicking the non-focusable count text blurs Zoom out without a `focusin` event. The overlapping bar stays visible until the next map or focus event. Shared-link startup and keyboard focus transfer both passed.
