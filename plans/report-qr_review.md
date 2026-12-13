# Review: report-qr

## Current state

- Status: complete
- Next action: none; accepted in round 1
- Base commit: `cb575f5a11a5dd912e544a956125ec8f6e377684`; snapshot: `/tmp/bsc-review/report-qr-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `report-qr-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-report-qr`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-13T21:00Z`

## Handoff, round 1

- Tree: `b2684c880ab0796005953669bdc47556ac04851b`
- Tier: Small
- Intended behavior and acceptance criteria:
  - Printed reports carry a QR code at the top right of page 1's band, about
    3/4 inch, with a caption and the address written out under it. On screen
    the code is hidden.
  - The two-page briefing's code opens the full report (`<city>/report/`),
    captioned "Full report, with the crash map".
  - The full report's code opens its own page (`<city>/report/`) and the
    residents' version's opens its own (`<city>/report/advocate.html`), both
    captioned "Web version, with links to the crash map".
  - The codes point at the published site (`city_report.SITE`), like every
    other printed address in the reports.
  - The written address breaks only after a slash, never at a hyphen in a
    city's name.
- Changed areas and affected producers and consumers:
  - `city_report.qr(url, caption)` builds the figure: an inline SVG from
    segno (error level M, 2-module white quiet zone, no fixed size, so CSS
    sets it), the caption, and the address.
  - `city_report.body`, `city_report.briefing` and `advocate_report.body`
    put the figure first in the band, so it floats right.
  - `style.css`: hidden at the top level; shown in the print rules, floated
    right, 0.75in square, balanced caption.
  - New dependency: `segno` (BSD licence, no dependencies of its own), in
    `pyproject.toml` and `uv.lock`.
- Pattern inventory: the three report pages with a band (briefing, full
  report, residents' version) all get a code. The county report is a
  different page and gets none.
- Verification:
  - `make check` | staged tree | 1881 passed, coverage 93.59% | slow tests deselected | bsc-implementer
  - `tests/test_actions.py::test_each_printed_report_has_a_qr_code_to_its_web_page`
    (made-up city): one figure per page, first in the band; its dark path
    equals segno's for the expected address; caption and address; the
    address's break points; the CSS hide and print rules.
  - Real-data trimmed build (3 cities, outside the repo): every briefing
    still prints on 2 pages. I looked at page 1 of the briefing, the full
    report and the residents' version, printed with Chrome: the code sits top
    right, the caption is two balanced lines, and the address breaks at
    slashes only.
- Condition inventory: n/a (Small).
- Settled decisions (do not re-report):
  - The codes are for paper only (Geoff chose this). They point at
    bikesafetyca.org, so they work once the reports are published.
  - segno is the new dependency (Geoff chose this).
  - The figure is `role="img"` with an aria-label naming the address, though
    it is hidden on screen.
- Known limitations and out of scope: no scan of the printed codes with a
  phone or decoder in this round. The test checks that the drawn modules are
  segno's for the address.

## Review, round 1

## Verdict, report-qr-1, round 1

- No blocking findings. All 19 targeted tests passed. I printed all three synthetic reports in Chrome and decoded the top-right QR code from each first page at 200 dpi with ZBar. The briefing and full report both encoded `https://bikesafetyca.org/mountain-view/report/`, and the residents’ report encoded that address with `advocate.html` appended. The briefing stayed at two pages. I did not test a physical print or live destinations.
- Verdict: accepted
