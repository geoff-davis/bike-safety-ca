# Review: report-draft

## Current state

- Status: complete (accepted in round 2)
- Next action: none
- Base commit: `18ff24669bd2b250a9725a689fa6fc8a2ce8aa76`; snapshot: `/tmp/bsc-review/report-draft-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `report-draft-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-report-draft`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-13T17:53Z`

## Handoff, round 1

- Tree: `d7a1a0586b0c01b5d496737d6ee682573bbc511e`
- Tier: Small
- Intended behavior and acceptance criteria: Geoff wants feedback on the city reports, so
  while they are drafts each says so and asks for comments.
  - New site setting `reports_draft` (`Site.reports_draft`, default false), set true in
    `site/cities.yaml`.
  - With it, the full report (`city_report.body`), the two-page briefing
    (`city_report.briefing`) and the residents' version (`advocate_report.body`) each get
    `city_report.draft_note(contact)` right under the opening band: a `p.warn` notice,
    "Draft for comment. This report is new and may change. Tell us what is unclear,
    missing or wrong." plus "Write to <mailto link>." when the site's `contact` is an
    email address (`city_report.write_to`, same pattern as `build.EMAIL`).
  - The city page's reports box (`build._reports_box`) gets a `span.draft` "Draft" label
    in its heading and a line asking for comments, with the same write-to link.
  - Without the setting, nothing changes. `draft=None` means not a draft; `""` means a
    draft with no address to write to.
- Changed areas: `site/build.py` (setting, `city_report_page` passes `draft`, `_reports_box`,
  `city_page` call), `site/city_report.py` (`EMAIL`, `write_to`, `draft_note`, `draft`
  parameter on `body` and `briefing`), `site/advocate_report.py` (`draft` parameter),
  `site/cities.yaml`, tests.
- Verification:
  - `make check` at the snapshot: lint, types, 1878 passed.
  - New tests: `tests/test_actions.py::test_draft_reports_say_so_and_ask_for_comments`
    (all three pages, placement right after the band, no notice without draft, non-email
    contact), `tests/test_site.py::test_draft_reports_are_labelled_in_the_city_pages_box`;
    the existing reports build test now also asserts no draft label without the setting.
  - Scratch real-data build of the three report cities with printing (deleted): every
    report, briefing and residents' page carries one notice and every box one label; the
    briefings still print within two pages (the build stops otherwise). Screenshots of the
    Palo Alto city page, full report and printed briefing page 1: the notice sits in the
    yellow caution box under the band, and the box label beside its heading.
- Settled decisions (do not re-report): the wording; the notice is printed too (the
  briefing is what gets handed out for comment); a config setting rather than a code
  constant, so it can be switched off without a code change. The reports stay out of the
  public build regardless (#321, #322).
- Known limitations and out of scope: no feedback form; comments go to the contact address.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, report-draft-1, round 1

- RD-01 (confirmed, blocking) at `src/bike_safety_ca/site/build.py:290,1452,3793`. With `reports_draft: true` and a blank YAML `contact:` line, the loader passes through YAML null. Both callers then pass None, the value that disables the notice. A synthetic build produced the reports box without its Draft label, and all three report renderers omitted the notice with that loaded value. Omitting the contact key or using `contact: ""` works. Normalize a null contact to the empty string on load so the notices remain visible without a mail link. Add a blank-contact config test.
- RD-02 (confirmed, nonblocking) at `src/bike_safety_ca/site/build.py:292`. Quoted `reports_draft: "false"` is a truthy string and enables the label. Consider rejecting non-booleans as the neighboring public setting does. An unquoted boolean works.
- All 16 selected tests passed. The synthetic long briefing with the draft notice and email printed on two pages.
- Verdict: changes required

## Handoff, round 2

- Tree: `6d6dd8c7c687f221a1ea1a4bf2d03086cd7d54b5`
- RD-01 fixed: `site.load` reads `contact` as `str(raw.get("contact") or "")`, so a blank
  `contact:` line (YAML null) becomes `""`: the notices and box label still show, without
  a mail link.
- RD-02 fixed: `reports_draft` is checked like `public`; a non-boolean (such as a quoted
  `"false"`) is refused with "reports_draft must be true or false".
- Tests: `tests/test_site.py::test_draft_reports_are_labelled_in_the_city_pages_box` now
  also loads a blank `contact:` with `reports_draft: true` (contact `""`, label shown, no
  `mailto:`) and a quoted `"false"` (refused).
- Verification: `make lint`, `make typecheck` clean; `tests/test_site.py`,
  `tests/test_actions.py`, `tests/test_city_summary.py`: 264 passed. Full `make check`
  runs again before the commit.

## Verdict, report-draft-1, round 2

- RD-01 and RD-02 resolved. With a blank contact and draft mode enabled, the city box retains its label and all three report versions show one notice without a mail link. Boolean false removes the notices and quoted false is rejected. All 17 targeted tests passed. No new findings.
- Verdict: accepted
