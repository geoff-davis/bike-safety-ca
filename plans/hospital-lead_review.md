# Review: hospital-lead (#312, hospital reports lead with findings)

## Current state

- Status: complete (accepted round 2)
- Next action: bsc-reviewer reviews round 1
- Base commit: `091950deaae42d653f8f6d0133d326dc7a2986ae`; snapshot: `/tmp/bsc-review/hospital-lead-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `hospital-lead-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-hospital-lead`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-13T03:57Z`

## Handoff, round 1

- Tree: `ee9869f87a30e50b6ade097e6b13c48af1250a59`
- Tier: Standard
- Intended behavior and acceptance criteria: issue #312, a first part. (1) On the site's hospital report pages (`report_page`), right under the title and place line, a "Key findings" box (`_report_lead`): a scope line (residents of the county or state, treated in an emergency department or admitted, the years; rates per 100,000 residents a year; the share admitted is of the injuries treated), the first finding of each section (the first `<li>` of the list right after each `<h2>`, stopping at "Limits"/"Appendix"), each followed by a link to its section, and the PDF link. Before this, a phone reader met the sharing box, purpose, source and ranges note before any finding (the issue measured ~1,658 px). Those notes stay, right after the box. The box is the site's only: hidden in print (added to the existing `@media print` hide list), so a printout still matches the PDF. (2) The printed report's chart captions name each panel by its title ("Injuries treated per 100,000 a year:", "Share admitted:", "E-bike share of injuries treated:", "Motor vehicle involved:") instead of "Left:"/"Right:", so they read right when a phone stacks the panels. `STACKED` stays for reports printed before this (the site shows it only when `SIDES` matches).
- Changed areas: `site/build.py` (`FINDING`, `NOT_FINDINGS`, `_report_lead`, `report_page`, `SCREEN` styles), `hospital/profile.py` (two captions), tests (`test_site.py`: new `test_a_report_page_leads_with_its_scope_and_findings`; two assertions on the print hide list gain `.findings`, since the box is hidden in print; `test_hospital_profile.py`: caption assertions).
- Pattern inventory: "Left:"/"Right:" appeared only in those two captions in `profile.py`.
- Verification: `make check` | staged tree | 1864 passed | none | bsc-implementer-5. Real site built to a temp folder; Santa Clara County at 390 px: title, place, then Key findings with five findings and links, PDF link, then the sharing box, purpose/source, ranges note, "On this page" and the charts. Stored reports keep "Left:"/"Right:" until the hospital reports are reprinted (output data, not in this change).
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | section without a list skipped, heading match does not cross sections | test_a_report_page_leads_with_its_scope_and_findings | caught | first version crossed; fixed |
  | stops at Limits | same | caught | |
  | place line with no years → no scope | same | caught | |
  | heading with no ": " (no place line) → no box | not exercised by a dedicated test | not exercised | `under` stays empty |
  | box hidden in print | test_what_a_report_page_gains_for_the_screen_is_kept_off_a_printout | caught | |

- Settled decisions (do not re-report): the box is site-only, not part of the PDF; publication instructions, purpose/source and the ranges note stay visible right after it; the in-text "On this page" nav stays where it was (before the first section).
- Known limitations and out of scope: not done in this part: the youngest-ages overlap explanation, a link from each chart to its appendix table, reprinting stored reports. No publish.

## Verdict, hospital-lead-1, round 1

- HL-01 (confirmed, blocking the stated stopping rule) — `src/bike_safety_ca/site/build.py:2908–2929`. The loop sees Limits or Appendix only when the heading is immediately followed by a list. I rendered a synthetic report through `pdf.page` and `report_page` with a dated place title, a Limits heading followed by prose, an Appendix heading followed by prose, then a Sources heading with a bullet. The source citation appeared in Key findings with a Sources link. The current generated profiles start Limits with a list and avoid this failure.
- Stop at the first Limits or Appendix heading independently of its following content, then extract findings only from the preceding sections. Test both boundaries with prose or a table followed by a later section with a list.
- All 148 site and hospital profile tests passed. Synthetic county and statewide profiles each produced five linked findings. Chromium produced the same 11 pages of extracted text with and without the lead in the synthetic statewide report.
- Verdict: changes required

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/hospital-lead-r2/`; Tree: `24ade671f85765dce3b3b55fea8b6ce175b10aad`
- HL-01 fixed: `_report_lead` cuts the body at the first `<h2 id=...>` whose heading starts with "Limits" or "Appendix", whatever follows it, and takes findings only from what comes before.
- Test: `test_a_report_page_leads_with_its_scope_and_findings` now builds both boundaries (Limits, "Appendix: tables") followed by prose and by a table, then a later Sources section with a list, and checks the citation is not a finding.
- Checks: `make lint`, `make typecheck` pass; `pytest tests/test_site.py tests/test_hospital_profile.py`: 148 passed.

## Verdict, hospital-lead-1, round 2

- Tree: `24ade671f85765dce3b3b55fea8b6ce175b10aad`
- HL-01 resolved. Nine synthetic reports rendered through `pdf.page` and `report_page` kept the first finding and its link while excluding later citations from Key findings. This held for Limits, Appendix and both together, followed by prose, a table or a list.
- All 148 site and hospital profile tests passed. No blocking findings remain.
- Verdict: accepted
