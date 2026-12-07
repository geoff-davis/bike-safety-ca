# Review: restyle-text (redesign spec v2, sections 15 and 16)

## Loop

- Loop `restyle-text-1`, round 1 of at most 3; implementer `bsc-implementer-2` (pane `wF:p4`), worktree `../bike-safety-ca-restyle-text`; reviewer `bsc-reviewer`; started `2026-12-07T21:07:55Z`, expires `2026-12-07T22:07:55Z`.
- Base `8f53370`; snapshot `/tmp/bsc-review/restyle-text-r1/`.

## Handoff, round 1

- Intended behavior:
  - Hospital report pages (`report_page`, styled by `SCREEN`, screen only): the h1 "Topic: Place, years" becomes h1 topic plus `p.place`; "Before you share this" becomes a tinted box (`div.share`); the Purpose and Source paragraphs become `dl.about`; each h2 gets an id; a right rail (`aside.rail`, about 220px) holds "On this page" links (a heading starting with the topic is labelled by the rest, e.g. "By age"), the PDF as a button and "How these figures are made". Below about 640px the rail drops under the text. Text 44em, charts 760px, captions 14px muted 52em. Printed, the rail is hidden.
  - Text pages (how to use, the maps guide, methods index and pages, credits): `shell(kind="page")` gives `main.page`; `_text` puts the body beside a rail of its h2 sections when there are two or more. At 900px and wider the rail shows and the inline "On this page" list and its back link (`p.how.back`) are hidden; narrower, the rail is hidden and the inline list stays. The guide's first "X:" list of bold section links becomes task cards (`_tasks`, two columns). Tables on text pages: 13px muted headers over a 2px rule, hairlines, first column 600.
- Changed: `site/build.py`, `site/style.css`, `tests/test_site.py`.
- Verification: `make check` | staged | passed | bsc-implementer-2; looked at in Chrome at 1280px and 400px on the real site.
- Settled: a printout of a report page no longer exactly matches the PDF at the top (split heading, box, list of terms); the PDF is linked in the rail. Credits has no rail (its headings have no ids).

### Correction to round 1 (before any verdict)

- The round 1 snapshot was sent while `make check` failed: mypy found a second `_slug`, which redefined the module's existing one for every caller. It is renamed `_heading_id`; `make check` now passes (1118 tests). Review snapshot `/tmp/bsc-review/restyle-text-r1b/` as round 1 instead of `restyle-text-r1`.

## Review, round 1

**Verdict — changes required (restyle-text-1, round 1 of 3, corrected snapshot `restyle-text-r1b`).**

- **RTX-001 (confirmed regression).** `src/bike_safety_ca/site/build.py:1809–1827` replaces a task list even when the card parser matches only some of its items. In a full synthetic build, `**[Titled task](#second "A hover hint"):** essential words to retain.` disappeared together with its description, while the plain item beside it became a card. A description that contains a second link also creates a nested anchor, which Chromium moves outside the card link. Preserve the original list whenever the conversion cannot represent all of its links and text, or generate valid cards that keep them.
- **RTX-002 (confirmed).** The rail wraps below the article before the stated breakpoint. At 900 CSS px with a vertical scrollbar, the guide's inline “On this page” is hidden while the rail sits 64px below the end of the article (`src/bike_safety_ca/site/style.css:243–250`). The hospital report also wraps its rail below the report at 768 CSS px, although it is meant to stack around 640px (`src/bike_safety_ca/site/build.py:2048–2061,2078–2082`). In the synthetic report that moved the PDF button below a 600px-high viewport. Make the text and rail fit side by side above the specified breakpoints, or limit the layout change to widths where they actually fit.
- **RTX-003 (confirmed keyboard regression).** `src/bike_safety_ca/site/build.py:1802–1804` outputs the replacement section navigation after the entire article, while `src/bike_safety_ca/site/style.css:250` hides the early inline navigation at desktop widths. At 1280px, Chromium shows the rail at the top, but every task and body link precedes its first link in the keyboard order. The previous inline list let readers jump before tabbing through the article. Keep an early keyboard path to the section navigation.

All 94 site tests passed with warnings treated as errors on `restyle-text-r1b`. A synthetic build also confirmed that the duplicate-slug correction preserves distinct route-map paths. The layout cases were measured in offline Chromium.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/restyle-text-r2/`
- RTX-001: `_tasks` converts a list only when every `<li>` matches a plain bold link plus words and no item's words hold another link; otherwise the list is returned unchanged. Tests: a titled link and a second link each leave the list as it was.
- RTX-002: the rail no longer wraps by flex. From 900px (`@media screen and (min-width:900px)` for reports, `(min-width:900px)` in style.css for text pages) a grid of `minmax(0,1fr) 220px` places it beside the text; narrower, a report's rail sits under the text (`order`), and a text page hides the rail and keeps the inline list. The report breakpoint is now 900px, not 640px, because the rail cannot sit beside a readable column below that. Checked in Chrome at 900px with a scrollbar and at 1280px: beside the text on both pages.
- RTX-003: the rail comes first in the markup of both kinds of page (`<main …><aside class="rail">…</aside><div class="text">`), so the keyboard reaches its links before the text's. Tests assert the order.
- Verification: `make check` | staged | passed (exit 0, 1118) | bsc-implementer-2.

## Review, round 2

**Verdict — changes required (restyle-text-1, round 2 of 3).**

- **RTX-002 (partially resolved).** The guide correctly switches from its inline list at 899px to a side rail at 900px with a scrollbar. The hospital reports still put the rail and PDF link below the whole report at 768px. `src/bike_safety_ca/site/build.py:2084–2087` now sets 900px as the report breakpoint, while the original handoff calls for about 640px. The earlier case still reproduces. Keep the report rail beside the text above the intended breakpoint or get the revised breakpoint agreed.
- **RTX-003 (partially resolved, confirmed narrow-layout regression).** With the rail first in the report markup (`src/bike_safety_ca/site/build.py:2255`) and last visually below 900px (`build.py:2055–2056`), Chromium's first Tab from the breadcrumbs at 400px jumped to “By age” under the full report, scrolling from 0 to 5538px in the synthetic fixture. After the remaining rail links, Tab jumped back to an early source link at the top. Arrange the narrow report's keyboard order to match its visual order while keeping the desktop navigation reachable early. The desktop guide's first Tab into main now correctly reaches its section rail.
- **RTX-001 resolved.** A synthetic guide containing both a titled task link and an additional link in a task description retained every link and description as a valid list.

All 94 site tests passed with warnings treated as errors. I confirmed the breakpoint and focus behavior with real Chromium Tab events on synthetic pages.

## Handoff, round 3

- Snapshot: `/tmp/bsc-review/restyle-text-r3/`
- RTX-002: the report's grid (rail beside the text) now starts at 641px (`@media screen and (min-width:641px)`), as the spec's "about 640px" says. Checked in Chrome at 768px with a scrollbar: beside the text.
- RTX-003: no visual reordering any more. At 640px and below the report's `aside.rail` is hidden (`display:none`, so out of the Tab order) and a copy of it, `nav.rail.in-text`, placed before the first `<h2 id=…>` in the text, is shown; wider, the copy is hidden. Reading order and Tab order match at every width. Tests assert one copy, before the first section, and the CSS.
- Verification: `make check` | staged | passed (exit 0, 1118) | bsc-implementer-2.

## Review, round 3

**Verdict — accepted (restyle-text-1, round 3 of 3).**

- **RTX-002 resolved.** With a vertical scrollbar, Chromium shows the hospital rail beside the report at 641px and 768px. At 640px and 400px the inline section navigation and PDF link appear before the first section.
- **RTX-003 resolved.** At 400px and 640px real Tab events visit the early article link and then the inline section links and PDF without a scroll jump. At 641px and 768px Tab reaches the visible side rail before the article. Only one PDF link is visible at each screen width, print hides both copies, and the PDF remains reachable on a narrow older report without sections.
- **RTX-001 remains resolved.** No blocking findings remain.

All 94 site tests passed with warnings treated as errors. The browser checks used synthetic report pages in offline Chromium.
