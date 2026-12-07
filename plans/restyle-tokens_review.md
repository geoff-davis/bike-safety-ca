# Review: restyle-tokens

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 2
- Base commit: `f178d75`; snapshot: `/tmp/bsc-review/restyle-tokens-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `restyle-tokens-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `../bike-safety-ca-restyle-tokens`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Started (UTC): `2026-12-07T00:34:52Z`
- Expires (UTC): `2026-12-07T01:34:52Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria: step 1 of the site redesign
  (tokens and typography). Site pages take the new colour tokens (`--fg`
  #14202b, `--muted` #55636e, `--line` #d0d7d4, new `--hair` #e6eae8,
  `--accent` #17643a, new `--accent-hover` #0f4a2a, `--soft` #eef3ee), the
  self-hosted Public Sans (one Latin variable woff2, weights 400 to 700, with
  its OFL licence copied beside it and a line on the Credits page), the new type
  scale (h1 44px, h2 28px, h3 21px, lead 19px, nothing under 13px), a
  1080px container with 24px sides (16px on a phone), one 42em text measure,
  tabular figures in tables. The bar becomes a wordmark ("Bike Safety CA", a
  link home with the mark) on the left and the site's links on the right, each
  at least 44px tall; the breadcrumb moves to its own 14px muted line under the
  bar, and the home page has none. The police-reports warning becomes a bordered
  callout with an inline SVG icon in place of the "⚠" character. The draft
  label takes the new colours. Hospital report pages (`SCREEN`) take the same
  bar, crumbs line, accent, font and sizes; map pages only take the new accent
  in their bar and link colour (their layout is a later step).
- Changed areas and affected producers and consumers:
  `site/build.py` (`FONTS`, `FONT_CREDIT`, `WORDMARK`, `ACCENT`,
  `FONT_STACK`, `_wordmark`, `_bar`, `WARN_ICON`, `_font_face`;
  `_crumbs` gains `marked`; `shell`, `report_page`, `SCREEN`,
  `BAR_STYLE`, `MAP_DRESS`, `credits_page`, `build` copying the fonts),
  `site/style.css`, `site/fonts/` (new), `tests/test_site.py`.
  The map pages' bar (`add_bar`) still uses `_crumbs` with the mark.
- Pattern inventory: every `#0a6657` in build.py replaced by `ACCENT` (none
  left); every font size under 13px in style.css and `SCREEN` raised to 13px
  or 14px.
- Verification: `make check` | staged tree | 1092 passed, lint and types clean
  | slow tests deselected as usual | bsc-implementer-2. Built the real site
  with this branch and looked at the home page, two city pages, a county report
  at 1280px and a city page at 390px in headless Chrome.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Home page has no crumbs line | test_the_site_has_a_page_per_city_and_copies_only_named_files | caught | |
  | City page: wordmark once, crumbs line between header and main | same test | caught | |
  | Report page: wordmark bar, crumbs line, crumbs kept off print | hospital report tests | caught | |
  | Fonts copied into the site | expected-files set | caught | |
  | Warning carries the SVG icon | test_a_city_page_warns_of_a_lasting_fall_in_police_reports | caught | |

- Settled decisions (do not re-report): the wordmark text "Bike Safety CA" is
  the spec's placeholder; table headers keep their uppercase; only the Latin
  subset of the font is shipped (other characters fall back to Helvetica
  Neue/Arial); map pages keep their own font for now.
- Known limitations and out of scope: home page index, city page sections, map
  toolbars and rendering (later steps of the spec).

## Review, round 1 of 3

Loop `restyle-tokens-1`. **Round 1 verdict — Changes required.**

- **RT-001 (confirmed).** The hospital report screen styles in `src/bike_safety_ca/site/build.py:1815–1831,1843–1845` diverge from the shared type and layout scale. At 1280px Chrome computed a 36px title, 24px section headings and an 800px body cap on the synthetic hospital report. The sample site page used 44px, 28px and 1080px. At an actual 500px viewport the hospital report still used 24px side padding and a 36px title, while the site used 16px and 34px. Apply the shared screen sizes and gutters to the hospital report through its screen styles so print stays on its own scale.
- **RT-002 (confirmed).** The published crash map's body links retain the blue `--link` value in `src/bike_safety_ca/report/movement_map.html:8–12`. The site build inserts the green bar at `site/build.py:2373–2381`, but only route maps get the link styling at line 2401. On a synthetic crash map Chrome computed `#17643a` for a bar link and `#1a5fb4` for the data credits link. Apply the new accent to the crash map's content links when it is published.
- **RT-003 (confirmed).** `src/bike_safety_ca/site/style.css:69` drops the existing uppercase rule for table headers, contrary to the settled decision. Chrome computed `text-transform: none` for the synthetic methods table, so “Example heading” renders in mixed case. Keep the uppercase rule at the new size and weight.

All 135 targeted tests in `tests/test_site.py`, `tests/test_hospital_report.py` and `tests/test_report_ranking.py` passed with warnings treated as errors. The synthetic browser build loaded the local Public Sans asset on the methods and hospital pages and confirmed the 44px bar link targets.

## Handoff, round 2

- RT-001 fixed: the hospital report's screen styles use the site's scale and
  gutters: 1080px body with 24px sides, h1 44px, h2 28px, h3 21px, running
  text capped at 42em, and charts capped at 50rem so a 640-wide chart is not
  blown up. A new `@media screen and (max-width:640px)` block gives 16px sides,
  the phone nav spacing, and h1 34px and h2 24px, as style.css does. Print rules
  unchanged. `test_what_a_report_page_gains_for_the_screen_is_kept_off_a_printout`
  now expects three screen blocks and checks the phone one.
- RT-002 fixed: `dress_crash_map` puts `<style>:root{--link:#17643a}</style>`
  (`CRASH_MAP_DRESS`) at the end of a published crash map's head, after the
  map's own `--link:#1a5fb4`, so its content links, popup links and focus ring
  take the accent. A page with no head is left alone, as `dress_map` does. The
  standalone report map keeps its blue. New test
  `test_a_published_crash_map_takes_the_site_s_link_colour`.
- RT-003 fixed: table headings keep `text-transform: uppercase;
  letter-spacing: .04em` at 13px weight 600. New test
  `test_table_headings_keep_their_capitals`.
- Verification: `make check` | staged tree | 1094 passed, lint and types clean
  | bsc-implementer-2. Real-site build: the Los Altos crash map carries the
  override; county page looked at in Chrome at 1280px and 500px.

## Review, round 2 of 3

Loop `restyle-tokens-1`. **Round 2 verdict — Accepted.**

- **RT-001 — Resolved.** Chrome rendered the synthetic hospital report with 44px, 28px and 21px headings, a 1080px cap, and 24px side padding at 1280px. At a 500px viewport it used the same 34px and 24px primary headings and 16px side padding as the site's phone styles. The scope test confirms the new layout rules are confined to screen media.
- **RT-002 — Resolved.** Chrome computed `#17643a` for both the published crash map's data credits link and a link in its bar.
- **RT-003 — Resolved.** The synthetic methods table again renders its headers uppercase at 13px.

All 137 targeted tests in `tests/test_site.py`, `tests/test_hospital_report.py` and `tests/test_report_ranking.py` passed with warnings treated as errors. No new findings.

## Loop restyle-tokens-2, handoff round 1

- Implementer: `bsc-implementer-2` (Claude), pane `wF:p4`; reviewer
  `bsc-reviewer`; started `2026-12-07T01:32:40Z`, expires `2026-12-07T02:32:40Z`; at most 3 rounds.
- Snapshot: `/tmp/bsc-review/restyle-tokens-2-r1/`
- Change since loop 1's acceptance (Geoff's font guidance): the fallback after
  Public Sans is now the device's interface font. style.css body and
  `FONT_STACK` are `"Public Sans", system-ui, -apple-system, "Segoe UI",
  Roboto, "Helvetica Neue", Arial, sans-serif`. A new `SYSTEM_STACK` (the same
  without Public Sans) is used by the map pages' bar (`BAR_STYLE`), which
  does not load the font. The font stays one linked file
  (`fonts/public-sans-latin.woff2`); no page inlines it (report pages carry
  only an `@font-face` rule pointing at that file). PDFs unchanged.
- Verification: `make check` | staged tree | 1094 passed | bsc-implementer-2.
  Real-site build in Chrome: crash map bar and toolbar at 1280px and 390px fit
  in the system font; Los Altos page with the font file withheld lays out at
  1280px and 390px.

## Review, loop restyle-tokens-2, round 1 of 3

**Round 1 verdict — Accepted.**

In Chrome, a synthetic home page and hospital report loaded the same local Public Sans font and used the same fallback stack. With the font file removed from the synthetic build, both matched the browser's `system-ui` text measurement. The published crash map's bar matched `system-ui` with the font file present, and the page defined no Public Sans face. The hospital font override remains confined to the screen styles.

All 137 targeted tests in `tests/test_site.py`, `tests/test_hospital_report.py` and `tests/test_report_ranking.py` passed with warnings treated as errors. No findings.
