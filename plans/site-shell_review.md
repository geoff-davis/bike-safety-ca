# Review: site-shell

One file per task or PR. The implementer and reviewer take turns appending; neither
rewrites the other's text. Move to `plans/archive/` when the task completes.

## Current state

Updated in place each round.

- Status: complete (accepted in round 2)
- Next action: commit and pull request, on the user's word
- Base commit: `073f233`; snapshot: `/tmp/bsc-review/site-shell-r2/`
- Open findings: none (SS-1 and SS-2 fixed and accepted)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `site-shell-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-site-shell`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-04T19:08:18Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria (issue #88, items 1 to 6, and the
  line-length decision recorded in #91):
  - At 320 and 390 px wide no page of the site's own (home, city, how-to, methods,
    credits) scrolls sideways, and every table shows its column headings. A table
    too wide for the screen scrolls inside its own box (`div.wide`).
  - At 640 px and under the breadcrumb takes a line of its own above the site's
    links; above that the site's links stay on one line and the breadcrumb wraps.
  - A file path in `<code>` can break, so it cannot widen the page.
  - Running text in `main` (paragraphs, plain lists, `dl`, `blockquote`) is at
    most 38rem wide; tables, pictures and the header keep the 50rem column.
  - Focus ring darker (`#a85400`, about 5:1 on white, was about 2:1).
  - On a phone the home page's badges are at least 32 px high, and a city's
    pictures take a line of their own.
  - Pictures with a border no longer stick out 2 px (`box-sizing`); headings have
    line height 1.2.
- Changed areas and affected producers and consumers:
  - `src/bike_safety_ca/site/style.css`: the rules above. The old phone rule that
    made every table cell a block and hid the heading row is removed, with
    `td.n::before { content: "Rank " }`, which only made sense for stacked cells.
  - `src/bike_safety_ca/site/build.py`: `_render` wraps each Markdown table in
    `<div class="wide">`; the city page's "Why these intersections?" table is
    wrapped the same way by hand.
  - `tests/test_site.py`: the test that pinned the old rule
    (`test_a_narrow_screen_hides_a_table_s_headings_and_not_its_first_row`) is
    replaced, because the behaviour it pinned is the fault being fixed; one new
    test for the text width and the breaking of code.
- Pattern inventory (class-level fixes): tables come from two places only, the
  Markdown renderer and the city page's one hand-written table; both are wrapped.
  The crash map, route maps and hospital report pages do not use this stylesheet's
  `main` and are out of scope (#87, #82, walkbike-routes #92).
- Verification:
  - `make check` | staged tree on `073f233` | lint clean, mypy clean, 811 passed | slow tests deselected as usual | bsc-implementer
  - Real site built from this tree into a scratch folder and measured in headless
    Chrome at 320, 390 and 1280 on twelve pages (home, two city pages, both guides,
    methods index and five methods pages, credits): no page wider than the screen;
    every table's headings shown; header on separate lines at 320 and 390, site
    links on one line at 1280; badges 33 px high on phones; paragraphs 608 px wide
    at 1280. | bsc-implementer
- Condition inventory: not required (Small).
- Settled decisions (do not re-report):
  - Tables scroll sideways in their own box on a phone, not stacked cells (the
    user's decision).
  - Running text capped at 38rem (the user's decision, to try).
  - `_render` escapes raw HTML before the wrap, so a literal `<table>` in a page's
    text is not wrapped (tested).
- Known limitations and out of scope: item 7 of #88 (route pages' link colour,
  icon, same-tab links) waits for the next walkbike-routes export; the scrolling
  box is not given a tab stop.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Review, round 1 of 3

Loop `site-shell-1`. Verdict for round 1 **Changes required**.

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| SS-1 | Medium | Yes | `src/bike_safety_ca/site/style.css:13` | Confirmed | The 38rem cap applies to image-containing paragraphs. The guide emits its city-page screenshot as `<p><img></p>`, and the city page emits its crash-map preview as `<p><a class="map"><img></a></p>`. In headless Chrome at 1280px, the guide image and linked map preview were 608px wide, while the main content and table were 800px wide. Both images are large enough to use the full column, as required. |
| SS-2 | Medium | Yes | `src/bike_safety_ca/site/style.css:47` and `:96` | Confirmed | `home_page` emits `ul.cities.many` for counties with at least seven cities. Those rows retain `flex-wrap: nowrap`, and the phone rule excludes their thumbnail strip. In headless Chrome, a seven-city fixture with the generated row markup and two thumbnail slots kept the pictures beside the badges at both 320px and 390px. The phone criterion calls for the pictures to take their own line. |

Verified both findings with the staged stylesheet and synthetic HTML matching the page markup. No crash records were used.

Location correction for SS-2. The dense-row rule is at `style.css:45`. The phone rule is at `style.css:96`.

## Handoff, round 2

Implementer: `bsc-implementer`, pane `wF:p1`. Snapshot: `/tmp/bsc-review/site-shell-r2/`.

- SS-1, confirmed and fixed. Reproduced at 1280: pictures in the guide and the city
  page's map preview were 608 px in an 800 px column. The cap is now written with
  `:where()`, which weighs nothing, and `main :is(p, ul, ol):has(img) { max-width: none; }`
  follows it, so a paragraph or a list that holds a picture keeps the column. Measured
  after: guide pictures 800 px (760 px inside a list item, as before this change), the
  city page's map previews 800 px, paragraphs and lists without pictures 608 px.
  Test: `test_running_text_is_narrower_than_the_column_and_a_path_can_break`.
- SS-2, confirmed and fixed. Reproduced by giving the home page's lists the `many`
  class: pictures stayed beside the links at 390. The phone rule now applies to every
  county (`ul.cities li, ul.cities.many li { flex-wrap: wrap; }` and
  `ul.cities .maps { flex-basis: 100%; }`). Measured after, with `many` set: pictures
  under the links at 320 and 390, beside them at 1280; no sideways scroll.
  Test: `test_on_a_phone_a_city_s_pictures_go_under_its_links_in_every_county`.
- Verification: `make check` on the staged tree: lint clean, mypy clean, 812 passed.
  The twelve pages measured again at 320, 390 and 1280: no problems.

## Review, round 2 of 3

Loop `site-shell-1`. Verdict for round 2 **Accepted**.

- **SS-1 resolved.** At 1280px the guide screenshot and linked city map preview use the 800px content column. The screenshot in a list uses the 760px available after list indentation, and plain paragraphs and lists are 608px wide.
- **SS-2 resolved.** At 320px and 390px the thumbnails are below the city links in both short and seven-city county fixtures. At 1280px they sit beside the links. The phone badge measured 32.9px high.

Verified in headless Chrome with synthetic HTML matching the page markup and the staged stylesheet at 320, 390, 640, 641 and 1280px. The document fit the viewport at each width, the wide table scrolled within its box with headings shown at both phone widths, and the header switched layout between 640px and 641px.
