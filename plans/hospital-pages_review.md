# Review: hospital-pages

One file per task or PR. The implementer and reviewer take turns appending; neither
rewrites the other's text. Move to `plans/archive/` when the task completes.

## Current state

Updated in place each round.

- Status: complete (accepted in round 2)
- Next action: commit and pull request
- Base commit: `073f233`; snapshot: `/tmp/bsc-review/hospital-pages-r2/`
- Open findings: none (HP-1 fixed and accepted)
- Decisions needed from the user: whether to make the e-bike report again (see limitations)

## Loop

- Loop ID and round: `hospital-pages-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-hospital-pages`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-04T19:33:53Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria (issue #82):
  - Each hospital report page on the site (two county pages, two statewide) has a
    head with a viewport, a title ("report heading | site title") and the icon, the
    site's bar in a `header`, the report in `main`, and the site's footer. On a
    phone the page is the screen's width and never scrolls sideways.
  - On screen a chart takes the column's width. Under 36rem a chart of two panels is
    replaced by one picture per panel, one under the other; a chart of one panel and
    a table too wide for the screen scroll sideways in their own box.
  - A "Download this report (PDF)" link sits under the heading.
  - Nothing added is printed: a printout of the page is the report alone.
  - The CDPH/EpiCenter credit and the reuse notice stay.
  - `hospital/pdf.py` writes a head (viewport, title) for reports made from now on;
    the site reads stored pages with or without one, so no report is made again.
  - One name in the breadcrumbs: "Bike injuries treated in hospital, <place>".
- Changed areas and affected producers and consumers:
  - `src/bike_safety_ca/site/build.py`: `report_page` (new signature: `site`,
    `printed`), `_for_screen`, `SCREEN`, `_foot` (shared with `shell`), the two
    callers in `build`, and the state page's breadcrumb.
  - `src/bike_safety_ca/hospital/charts.py`: new `panels(svg)`, which splits a
    stored two-panel chart into one picture per panel, and returns `[]` for a
    picture it does not recognise.
  - `src/bike_safety_ca/hospital/pdf.py`: `page()` writes `<head>` and `<body>`.
  - `docs/guide.md`: one paragraph.
  - Tests: `tests/test_site.py`, `tests/test_hospital_report.py`,
    `tests/test_hospital_rates.py`. Changed expectations: the county breadcrumb
    (the naming change), the fallback note's exact text in place of a loose
    `"report.pdf" in county`, and the canonical link now expected inside `<head>`.
- Pattern inventory: the four report pages all go through `report_page`.
- Verification:
  - `make check` | staged tree on `073f233` | lint clean, mypy clean, 815 passed | slow tests deselected as usual | bsc-implementer
  - The real site built from this tree into a scratch folder and measured in headless
    Chrome at 320, 390 and 1280: page width equals the screen's at each; body text
    16 px (was 5 to 6 px on a phone); charts 288 and 358 px per panel on phones and
    800 px at 1280 (were 193, 236 and 592); no element sticks out of the page. A
    Chrome printout of a built county page matches a printout of the stored report
    page pixel for pixel. | bsc-implementer
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | stored page with a head, and without | parametrized page test in `test_site.py` | caught | both read |
  | a page that is not a report | `test_site.py` | caught | refused with an error |
  | two-panel chart of each kind (`ranged`, `lines`, `by_age`) | `test_hospital_report.py` | caught | split |
  | one-panel or unknown picture | `test_hospital_report.py` | caught | `[]`, kept whole and scrolling |
  | rules outside `@media screen` | `test_site.py` | caught | only hide added parts |
  | report with no stored page (Markdown fallback) | existing fallback test | caught | note points at the PDF |

- Settled decisions (do not re-report):
  - No report is made again in this change, and nothing queries EpiCenter.
  - The reports' own headings ("Bicycle injuries…") are unchanged; only the site's
    breadcrumbs take the one name.
- Known limitations and out of scope:
  - The e-bike page still says its chart is in the PDF: that report has no stored
    page, and the chart cannot be drawn from the rounded figures in its Markdown. It
    needs the report made again from stored tables, which waits for the user.
  - The issue's check on place, period and unit beside each headline figure is not
    part of this change.
  - Checked in headless Chrome's phone emulation only.
  - This branch changes `shell`'s footer line; other open branches touch `build.py`
    elsewhere.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Review, round 1 of 3

Loop `hospital-pages-1`. Verdict for round 1 **Changes required**.

| ID | Severity | Blocking | Location | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| HP-1 | Low | Yes | `src/bike_safety_ca/site/build.py:1186` | Confirmed | The 26rem cap stops the stacked panels from filling the report column at widths that still use the narrow layout. Chrome rendered the panels at 416px in a 508px column at a 540px viewport and at 416px in a 543px column at a 575px viewport. The unused width leaves chart labels smaller than the requested full-column layout. |

I verified with a synthetic report in Chrome that the document fits the viewport at 320, 390, 576, 577 and 1280px, that wide tables and single-panel charts scroll locally at phone widths, and that both printed pages rasterize identically to the original stored report. Both stored HTML formats produced the same site page.

## Handoff, round 2

Implementer: `bsc-implementer`, pane `wF:p1`. Snapshot: `/tmp/bsc-review/hospital-pages-r2/`.

- HP-1, confirmed and fixed. The 26rem cap on a stacked panel is removed, so a panel
  takes the column's width like every other chart (`figure svg{width:100%}`).
  Measured on a built county page: panels 288, 358, 508 and 543 px in columns of
  288, 358, 508 and 543 px at screens 320, 390, 540 and 575 px wide; at 600 and
  1280 the whole chart is shown at 568 and 800 px. No page scrolls sideways.
  Test: `test_a_report_s_stacked_panels_take_the_column_s_width`.
- Verification: `make check` on the staged tree: lint clean, mypy clean, 816 passed.

## Review, round 2 of 3

Loop `hospital-pages-1`. Verdict for round 2 **Accepted**.

**HP-1 resolved.** Both stacked panels measured 508px in the 508px column at a 540px viewport and 543px in the 543px column at 575px. They also filled the column at 320, 390 and 576px. The whole chart filled the column at 577 and 1280px.

I verified with a synthetic report in Chrome that the document fit the viewport at all seven widths and that wide tables and single-panel charts scrolled within their boxes at phone widths. The two stored HTML formats produced the same site page, and the two printed pages matched the stored report pixel for pixel.
