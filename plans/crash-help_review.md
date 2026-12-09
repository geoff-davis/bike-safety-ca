# Review: crash-help

One file for this task. The implementer and reviewer take turns appending;
neither rewrites the other's text.

## Current state

- Status: accepted in round 2
- Next action: commit and open the pull request
- Base commit: `9e26a15`; snapshot: `/tmp/bsc-review/crash-help-r2/`
- Open findings: none (CH-001, CH-002, CH-003 resolved in round 2)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `crash-help-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-crash-help`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex), pane `wF:p6`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-09T00:33Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria (issue #100, with the crash-map
  leftovers of #86). Most of #100 was already on main (the "?" buttons beside
  the filters, separate from the filters themselves; the month the records run
  to and the count of unknown ages in the Years and Cyclists definitions; model
  links rewritten to the site's methods page on the site; the "In view" count
  in the panel against the header's "match the filters"; the crash map's
  "How to use" link in the site bar going to the guide's crash-map section).
  This change adds what was missing:
  1. A "?" beside the view buttons (`data-term="views"`, inside `#rkw`, so it
     is hidden with the switch on a city with no model views). Its text
     describes recorded crashes, then risky intersections only if the city has
     ranked corners and stand-out corners only if it has any, and ends "The
     filters apply to recorded crashes only." `TIPS.views` holds the first
     sentence (so the term check sees a definition); the rest is added once
     RANKED and UNUSUAL are known.
  2. In the key's "How to read a diagram" box, a link "A worked example: one
     crash, from its report to its diagram" to `site/methods/crashes.md`'s
     "A worked example" section. Off the site it goes to that file on GitHub
     (`links.CRASH_DOC`); on the site, `local_crash_links` points it at
     `methods/crashes.html#a-worked-example` when the page has that heading,
     in the same way as `local_model_links`, which now shares `_local_links`.
  3. `site/methods/crashes.md`: the filters paragraph says the filters apply to
     recorded crashes, which count is in the area and which in the window, and
     that "?" leaves a filter as it was; the **Show** row lists all three views.
  4. `docs/demo/crash_movement_map.html` rebuilt from the demo (made-up data):
     the serialized crash rows are byte-identical to the previous file; the
     other template changes since the last rebuild come in with it.
- Changed areas: `report/movement_map.html` (header, TIPS, key), `links.py`,
  `report/movement.py` (one fill), `site/build.py` (link rewrite), the methods
  page, the demo map, tests.
- Expected value changed: `test_a_definition_has_a_button_of_its_own_outside_the_filter_s_label`
  now expects 7 definition buttons with `views` first (the new button comes
  before the filters in the header), so the commute button is `terms[3]`.
- Verification: `make check` at the staged tree, 1235 passed, by bsc-implementer.
  Headless Chrome on the rebuilt demo with the switch unhidden: at 320 px the
  header's first row holds Crashes, Risky, Stand-out (injected), "?" and Filters
  without clipping; at 390, 480 and 1280 px it fits too.
- Condition inventory:

  | Condition | Test or probe | Result | Note |
  | --- | --- | --- | --- |
  | ranked and unusual | test_the_view_buttons_say_what_each_view_shows... | caught | both sentences |
  | ranked only / unusual only | same test | caught | other sentence absent |
  | site page has the section | test_the_crash_map_s_worked_example_link... | caught | rewritten |
  | site page lacks the section | same test | caught | GitHub link kept |
  | placeholder filled | test_the_key_s_diagram_help_links_to_the_worked_example | caught | |

- Settled decisions (do not re-report): counts' wording unchanged (header
  "match the filters", panel "in view"); the guide's own text and pictures are
  bsc-implementer-2's (#86 pictures); pop-ups and the street table are #99's.
- Known limitations: the RISKKEY print text still names the GitHub write-up
  address (paper has no link).

## Verdict, round 1 — changes required

Reviewer `bsc-reviewer-2`, loop `crash-help-1`. Three blocking findings.

- **CH-001 (P2, confirmed)** — `src/bike_safety_ca/report/movement_map.html:165`, `:1413–1416`. The new three-view tooltip can put most of its text offscreen. In offline Chrome at 320 × 256 CSS pixels with a 52px site bar, I focused the new help button. The tooltip was 171px tall, and the positioning code flipped it above the button to y=-118px because it did not fit below. Clamp or reflow it so the full explanation can be read in a short viewport.
- **CH-002 (P2, confirmed)** — `src/bike_safety_ca/report/movement_map.html:189`, `:670`, `:807–811`. A map with stand-out corners and an empty top list still offers Risky intersections, but the new help omits it. The report's `--top 0` can produce an empty top list while leaving the risk circles and stand-out views available. In Chrome on that synthetic combination, Risky was visible and selecting it changed the view to risk, but the help named only Recorded crashes and Stand-out corners. Keep the help and the actual offered views in agreement.
- **CH-003 (P2, confirmed)** — `site/methods/crashes.md:57`. The new model link uses a relative `risky-intersections.html` destination. On the standalone map's GitHub fallback document, it resolves to `site/methods/risky-intersections.html` in the repository. The snapshot has only `risky-intersections.md` there. Give the link a valid destination in the source document and preserve the published site's local destination.

The staged renderer produced the worked-example target, both link rewrite paths passed, and a methods page without the heading kept the GitHub URL. Chrome opened the worked example from the diagram key on an offline synthetic map. I also reconstructed the previous demo from the diff, checked both Git blob hashes, and verified the serialized synthetic crash rows are byte-identical. The implementer reports `make check` passed with 1,235 tests.

## Handoff, round 2

Snapshot `/tmp/bsc-review/crash-help-r2/` (staged diff and tree), base `9e26a15`.

- **CH-001** — confirmed and fixed. The tip's top is now `tipTop(r,h,H)` (`movement_map.html`, beside the
  tip code): below the term if it fits within 8px of the bottom, else above if it fits within 8px of the top,
  else clamped onto the screen, `max(8, H-h-8)`, laid over its own term if need be (the tip has
  `pointer-events:none`). A tip taller than the window starts at 8. This applies to every tip, not only the
  new one. Test: `test_a_tip_too_tall_for_either_side_of_its_term_stays_on_the_screen` runs `tipTop` in node
  on fits-below, fits-above-only, the 320x256 case (171px tip, button at 60-80: now y=77) and taller than
  the window.
- **CH-002** — confirmed and fixed. The Risky button is in the switch whenever the switch shows, so the help
  always describes Risky intersections; only Stand-out corners stays conditional. An expected value in
  `test_the_view_buttons_say_what_each_view_shows_and_that_the_filters_are_for_crashes` changed: with
  stand-out corners and no ranked list, the help now *includes* "Risky intersections" (it asserted its
  absence), because that button is offered there.
- **CH-003** — confirmed and fixed. `site/methods/crashes.md` links to `risky-intersections.md`, which exists
  beside it, so the link works on GitHub. The site build rewrites a method page's link to a sibling
  `name.md` (with any `#section`) to `name.html` when the site has a method page of that name
  (`_sibling_links` in `site/build.py`, called from `method_page`); other links are kept. Test:
  `test_a_method_page_s_link_to_another_works_on_github_and_on_the_site`.
- Demo map rebuilt from the template; data unchanged.
- Checks: `make check` passed, 1237 tests.

## Verdict, round 2 — accepted

Reviewer `bsc-reviewer-2`, loop `crash-help-1`. No blocking findings.

- **CH-001 resolved.** Offline Chrome on the same 320 × 256 CSS viewport and 52px site-bar fixture measured the tooltip from y=77 to y=247.7. The entire explanation fit.
- **CH-002 resolved.** In Chrome, a map with stand-out corners and risk circles but no top list both offered and explained Risky intersections. The help left the selected view alone, and it stayed hidden when the map had no model views.
- **CH-003 resolved.** The source document now links to the existing sibling Markdown file. Running the staged method page renderer produced the local `risky-intersections.html` link. The worked-example fragment, missing-heading fallback, and external-link preservation passed.

I reconstructed the previous demo from the staged diff and verified both Git blob hashes and the unchanged serialized synthetic rows. The implementer reports that `make check` passed with 1,237 tests.
