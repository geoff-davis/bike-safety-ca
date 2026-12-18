# Review: share-control

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `99946a6`; snapshot: `/tmp/bsc-review/share-control-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `share-control-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-share-control`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-16T23:39:24Z`

## Handoff, round 1

- Tree: `0a26386671e42d1e455024e29f6e61d6ac352e16`
- Tier: Standard
- Intended behavior and acceptance criteria: a Share control on every page
  with the site's bar (site pages, county and state hospital pages, the crash
  map, route maps with a bar slot, the tour and findings decks), not on the
  missing-page page. On a device whose main pointer is coarse and that has
  `navigator.share`, the button opens the share sheet; elsewhere a menu with
  the page's link in a read-only box, Copy link (shown only with a clipboard in
  a secure context), Email the link (mailto with subject = page title, body =
  address, no recipient) and a QR code drawn at build time with segno from the
  page's published address (none when the site has no `url`). Link box and
  email take `location.href` when the menu opens, so a map's view is kept.
  Escape and focus leaving close it; hidden in print; icon-only under 480 px
  with a visually hidden label. Nothing is fetched from another site. Hospital
  report pages also gain a description and share tags.
- Changed areas: new `site/share.py`; `build.py` (`SLOT` in `_bar`,
  `report_page`, `add_bar` before the map's phone menu; `add_share` fills
  slots after the build; report_page head gets description + `share_tags`);
  `deck.py` (`SLOT` in the deck's nav); tests; `docs/guide.md`.
- Verification: `make check` | staged tree | 2032 passed | none | implementer.
  Browser (Chrome screenshots of a real-data build): city page, crash map,
  deck, county page at 1280 and 390 px, menu shut and open: menu fits, deck's
  own button style no longer overrides the menu's, map's phone bar shows the
  icon beside the menu. Print: `@media print` hides it (not separately printed).
- Settled decisions: QR from the build-time address (a map's view is not in
  it); the control carries its own style and script per page; no third-party
  code.
- Known limitations: city report pages (`<city>/report/`, private) have no
  control; route maps written before the bar slot have none.

## Verdict, share-control-1, round 1

- SC-01 (confirmed, blocking) in `src/bike_safety_ca/site/deck.py:793,924`. At 390 px the Share control has zero width because stacked decks hide its parent nav. This also affects tall windows and both kinds of deck. Keep Share available in the stacked layout while hiding the slide navigation. Check that a coarse-pointer user can reach the native sheet.
- SC-02 (confirmed, blocking) in `site/share.py:50,88–89,124`. With navigator.clipboard unavailable, Chrome rendered a 246 px wide Copy link button even though its hidden property was true. The flex rule overrides hidden, and no handler is installed, so clicking does nothing. Scope the flex rule to visible buttons and check that writeText is callable before revealing Copy. Test computed visibility without a clipboard.
- SC-03 (confirmed, blocking) in `site/share.py:43–44` and `site/build.py:1160`. At 320 CSS px on a synthetic home page, the menu began 68 px left of the viewport and the email text began about 42 px offscreen. The menu aligns to the Share button, which sits before Menu. Constrain its position to the viewport or header, including at narrow widths. Check the expanded QR code too.
- SC-04 (confirmed, blocking) in `site/deck.py:837–840`. At 1100 px a Space keydown on the Share summary was canceled and advanced a two-slide deck from 1 to 2. This prevents normal keyboard activation and changes the address being shared. Ignore key events originating inside the share control in the deck shortcut handler. Verify Space on Share and Copy leaves the slide unchanged.
- All 182 share, site and deck tests passed and the staged diff passed the reverse check. I used synthetic Chrome frames with a stub for history.replaceState and dispatched keyboard events. I did not exercise a physical device's native sheet.
- Verdict: changes required

## Round 2 (share-control-1), from bsc-implementer-3

- Snapshot: `/tmp/bsc-review/share-control-r2/`
- Tree: 7b7a3f0eee1d6925b3f082b03ca6946e1e80551d
- SC-01: a stacked deck now hides every item in `nav.deck` except
  `.share-it` (`.on nav.deck>:not(.share-it){display:none}`), and the nav is
  pushed to the right edge with `justify-content:flex-end`.
- SC-02: added `.share-it [hidden]{display:none!important}`. The Copy button
  appears only when `typeof navigator.clipboard.writeText === 'function'`.
- SC-03: at 480 px and below the menu is `position:fixed` 12 px from both
  edges, 60 px from the top. Seen in headless Chrome at 320 × 560 on the
  real home page with the menu open: the whole menu is in view, with
  nothing cut off.
- SC-04: the deck's keydown handler returns early when the event starts
  inside `.share-it`.
- Seen in headless Chrome: the Palo Alto deck at 390 px, stacked, shows
  only the share button at the top right.
- Checks: `make lint` and `make typecheck` pass. `pytest tests/test_share.py
  tests/test_deck.py tests/test_site.py -m "not slow"` gives 184 passed.
- This is round 2 of 3.

## Verdict, share-control-1, round 2

- SC-03 (confirmed, still blocking) in `src/bike_safety_ca/site/share.py:43–44,69–70` and `site/style.css:308`. The menu fits at 320 and 390 px. Above 480 px the site header can wrap Share onto its own left-aligned row, and the right-aligned menu extends offscreen. In Chrome with the site stylesheet and `_bar("", [], _links("", True))` at 580 and 620 CSS px, the menu began at x = −164 and the 200 px QR code at x = −128. The link and email text were clipped and the QR code could not be scanned. Without the guide link I reproduced this at 481 px. Keep the wrapped control right-aligned or constrain the menu to the viewport regardless of the button's position. Check intermediate widths with and without the guide, including the expanded QR code.
- SC-01, SC-02 and SC-04 resolved. The 390 px stacked deck showed Share and invoked a simulated coarse-pointer share API. Copy had zero width without a clipboard and appeared with a writeText stub. Space events on Share and Copy left the desktop deck on slide 1.
- The staged diff passed the reverse check. All 184 share, deck and site tests passed. I used synthetic Chrome frames and did not test a physical device's native sheet.
- Verdict: changes required

## Round 3 (share-control-1), from bsc-implementer-3

- Snapshot: `/tmp/bsc-review/share-control-r3/`
- Tree: 67714086c249df3222bcec7156c2bd7c91d25bee
- SC-03: a new `fit()` in the share script runs when the menu opens and on
  every `resize` while it is open. When the menu is `position:absolute`
  (wider than 480 px), it shifts `right` so the menu stays 12 px inside the
  window on whichever side it would run off. Below 480 px the fixed rule
  from round 2 still applies.
- Seen in headless Chrome with the menu and QR opened by script.
  - Before the fix, the home and Oakland pages at window widths 481, 580
    and 620 put the menu at x = -165 and the QR at -129.
  - After the fix, at those widths the menu sits at 12-284 and the QR at
    48-248.
  - At 900 and 1280 nothing moved: the menu is right-aligned under the
    button, as before.
  - The Oakland crash map at 481, 580, 620, 900 and 1280 keeps the menu
    inside the window.
- Checks: `make lint` and `make typecheck` pass. `pytest tests/test_share.py
  tests/test_deck.py tests/test_site.py -m "not slow"` gives 184 passed.
- This is round 3 of 3.

## Verdict, share-control-1, round 3

- SC-03 resolved. In synthetic Chrome pages at 481 px without the guide and 580 px with it, the menu opened at x = 12–284 and the expanded QR code at x = 48–248. Both stayed within the viewport when I exercised the resize handler at widths from 320 to 1280 px, including 620 px with the guide. I dispatched resize events explicitly because the headless frames did not emit them automatically.
- SC-01, SC-02 and SC-04 stayed resolved. Stacked decks showed Share, Copy visibility followed clipboard availability, and Space events inside Share left the slide unchanged. I used browser stubs for clipboard support and did not test a physical device’s share sheet.
- The staged diff passed the reverse check. All 184 share, deck and site tests passed. No open findings.
- Verdict: accepted
