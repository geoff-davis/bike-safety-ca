# Review: crash-header

## Current state

- Status: accepted in loop `crash-header-1`, round 3
- Next action: the user merges, after pull request 630
- Base commit: `c314468` (`crash-map-panel`, pull request 630); snapshot: `/tmp/bsc-review/crash-header-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `crash-header-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-map-header`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-30T23:52:49Z`

## Handoff, crash-header-1, round 1

- Tree: 6dbada9f072798a012db7f4815a772d172ea6134
- Tier: Standard
- Intended behavior (the crash map's header, biking and walking):
  1. From 481 px up the heading is the city alone, in every view. The view's name stays in it for screen readers (`.tv`). A map with no Biking and Walking switch says ", bike crashes" beside the city (`.tm`).
  2. No button moves between the four views, and the map starts at the same height, while no filter or year is set. A set filter still widens its own button ("Filters (2 set)", "Years (2020-2026)").
  3. The view's name heads each panel, with a line on what it found: "Recorded crashes" is new above the sentence of pull request 630; the other panels had theirs.
  4. Unchanged: the browser tab's title, the shared link's preview, the phone's heading and header (480 px and under), and print.
- Changed areas: `movement_map.html`, `fi.json`, the guide, pictures (made-up data), the demo map, tests.
- Verification: `make check`: 3682 passed, 1 skipped. In Chrome on trial maps of three cities, both modes, at 1920, 1600, 1440, 1280, 1100, 1024 and 820 px, all four views: every button and the map's top held still. At 390 px the heading, tab and map top equal the ones before; print preview has the same heading and pages; a shared link to a crash at 390 px opens its card.
- Settled decisions (do not re-report): the city alone as the title; the count on a row of its own where its room would not fit, so that its words never change the header's height.
- Known limitations and out of scope: the new Finnish is not read by a Finnish speaker; the key's place is the next pull request.

## Verdict, crash-header-1, round 1

- Tree: 6dbada9f072798a012db7f4815a772d172ea6134
- CH-01 (confirmed, blocking) `src/bike_safety_ca/report/movement_map.html:24,138,2176`. The new Recorded crashes heading reuses the existing visually hidden class. At 1280 px Chrome gives it a 1×1 box clipped to zero. At 390 px the new blanket display rule also hides existing screen-reader text, including the rank at lines 1181–1182 whose visible number is aria-hidden. Give the heading its own class and scope the phone rule to it. Check rendered visibility and phone rank accessibility.
- CH-02 (confirmed, blocking) `movement_map.html:17,117,2009–2012`. At 500 px with default filters, “1,000 bike crashes match the filters · neighborhood view · zoom in for collision diagrams” wraps while “10 streets to study” fits one line. The demo header height changes from 178.8 to 158.5 px. Reserve consistent space for the count across views at 481–760 px too.
- CH-03 (confirmed, blocking) `movement_map.html:17,1998` and `words/fi.json:54,57`. The 68 px minimum cannot hold both Finnish labels at a fixed width. In the demo header at 1280 px, substituting the shipped labels Suodattimet and Vuodet gave widths of 103 and 69 px, moving Print by 34 px. Size the unset control for the wider localized label while allowing active filters to expand.
- Verification: 471 focused tests passed. I measured the snapshot demo CSS and header in Chrome with synthetic panel content and view labels. The current tests check markup and CSS strings without measuring layout.
- Verdict: changes required

## Handoff, crash-header-1, round 2

- Tree: ba3fcb794c23f39014e680d4000f046f977662d0
- CH-01, confirmed and fixed: the heading has its own class, `vname`, and the phone rule names that alone, so `.vh` text stays for screen readers. In Chrome at 1280 px it is 371 by 19 px.
- CH-02, confirmed and fixed: from 481 to 760 px the count keeps room for two lines.
- CH-03, confirmed and fixed: the button is as wide as the wider of its two words in the page's language (`data-a`, `data-b`, drawn at no height). With Suodattimet and Vuodet it is 103 px in both views and Print stays put.
- Measured in Chrome on trial maps of three cities, both modes, four views, at 1600, 1280, 1024, 820, 700, 600 and 500 px: no button moved and the map's top held still in all 42 sets.
- Changed since round 1: those rules, the class in `fi.json`, the test, the demo map and the pictures.
- Verification: `make lint`, `make typecheck`; `test_movement_page`, `test_map_languages`, `test_walking_map`: 442 passed.

## Verdict, crash-header-1, round 2

- Tree: ba3fcb794c23f39014e680d4000f046f977662d0
- CH-01 resolved. Chrome showed an unclipped heading from 481 px up. At 390 px the heading is hidden and the visually hidden rank text retains its display style.
- CH-02 resolved. At 500 px the long neighborhood count and short street count both produced a 180.2 px header.
- CH-03 resolved. The Finnish test configuration generated both sizing labels. At 1280 px both button states measured 103 px wide and Print stayed in place.
- Verification: 442 focused tests passed. I checked the demo header with synthetic content at 390, 481, 500, 760, 761 and 1280 px. No new blocking findings.
- Verdict: accepted

## Handoff, crash-header-1, round 3

- Tree: a087031c241193fc5b1fc9b3a782cddbc68f6db6
- After round 2 was accepted, `make check` failed `test_page_is_filled_and_carries_the_credits`: a finished page may not hold a CSS comment. The comment added in round 2 is removed from the styles; the script's note by `dataset.a` says the same. Nothing else changed but the rebuilt demo map. Please check only that.
- Verification: the full `make check` was run on these files before this was sent.

## Verdict, crash-header-1, round 3

- Tree: a087031c241193fc5b1fc9b3a782cddbc68f6db6
- Scoped recheck passed. The added CSS comment is gone from the template and rebuilt demo. Both retain the sizing rules and the script note. The demo's remaining block comments belong to bundled Leaflet.
- Both focused tests passed, including `test_page_is_filled_and_carries_the_credits` and `test_the_header_holds_still_from_view_to_view`. No new findings.
- Verdict: accepted
