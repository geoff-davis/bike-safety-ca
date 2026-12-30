# Review: report-street-changes

## Current state

- Status: complete, accepted in round 2
- Next action: pull request; the merge waits for the user
- Base commit: `6b272fe`; snapshot: `/tmp/bsc-review/report-street-changes-r2/`
- Open findings: none known; RSC-01 to RSC-03 fixed for round 2
- Decisions needed from the user: none

## Loop

- Loop ID and round: `report-street-changes-1`, round 1 of at most 3
- Implementer: `bsc-implementer` (Claude), pane `wF:p9`. Please write the verdict in this file only; it is polled, and no prompt to the pane is needed.
- Reviewer: `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-30T19:02:46Z`

## Handoff, round 1

- Tree: `b4934cc4f51bdb2a0daebf83d2c1c0cc0ae4d6b7`
- Tier: Standard
- Intended behavior and acceptance criteria:
  1. A city's private reports name streets without the dated street changes on record there. The full report's "Streets to study" and the route studies' findings (full and residents' reports) now give each confirmed change on the street, in the change list's own words (which state the part of the street), with its date, "(paint only)" where the record says so, and its source. A planned change is not told. A street that is only where a change ends, or whose name is inside another's (Broadway, Broadway Terrace), is not said to be changed.
  2. The reports are private and never on the public site, so no report page (`<city>/report/**`) has a Share button, a canonical or `og:url` address, a sitemap entry, or a printed or linked public address of a report. The printed code opens the city's public page. Every other page keeps its Share button and address unchanged.
- Changed areas: new `actions/changes_on.py` (the one matching rule), attached in `site/build.py:city_report_page`; drawn by `city_report._street_changes` through the existing `_changed_what`; `build.private_page` used by `add_share`, `add_addresses` and `sitemap`; `advocate_report._counts_link`; `docs/guide.md`.
- Pattern inventory: public addresses of a report were in the Share menu, canonical, `og:url`, sitemap, the QR code on three pages, the briefing's closing line and the counts file's written address. All are handled.
- Verification: full `make check`: lint and types pass, 3568 tests passed and 1 failed (the QR test's own expected text, which named the old address; fixed, `tests/test_actions.py` then passes, 167). The full test run is repeated on this tree during the review. All ten report cities were built before and after from the same maps: the only text differences are the intended ones, all ten briefings still print on two pages with the same parts, and no report page holds a public report address.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Label about a street, or only ending there | `test_which_street_a_label_is_about` | caught | |
  | Paint only, planned, ends here | `test_paint_only_is_said_and_a_planned_change_is_not_told` | caught | |
  | Change beside a route finding, or far along the street | `test_a_route_finding_tells_only_a_change_beside_it` | caught | 300 m |
  | More than three changes | `test_a_long_history_folds_after_the_newest` | caught | |
  | Report page or public page | `test_a_report_has_no_share_control_and_no_public_address` | caught | |

- Settled decisions (do not re-report): the slides name no streets, so they get no change line; the briefing gives none (two pages); the public city page's Streets to study is not changed here; a changed intersection's own note keeps its existing rule (`corner_states`).
- Known limitations and out of scope: labels are free text, so matching is by name order in the label; all ten cities' matches were read by eye.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, report-street-changes-1, round 1

- Tree: b4934cc4f51bdb2a0daebf83d2c1c0cc0ae4d6b7
- RSC-01 (confirmed, blocking) — `actions/changes_on.py:51–69`. With streets Grand Park Avenue and Park Avenue and the confirmed label "Grand Park Avenue (1st to Park Avenue): lanes", `attach` reports lanes on Park Avenue. Removing the extent leaves the shorter name as a matching suffix inside the longer one. Prefer the complete named street over an embedded name. Add this endpoint case alongside Broadway Terrace.
- RSC-02 (confirmed, blocking) — `actions/changes_on.py:51–69,120–142`. Passing the configured San Francisco lists to `attach` with street rows for Innes Avenue and Terry A Francois Boulevard returns neither change. The first is explicitly named after the slashes in `config/streets/sf_quick_builds.yaml:1172` but the earlier Avenue stops the search. The second appears without its middle initial in the label at line 2153. Handle the co-named streets and this known alias while keeping extent-only streets excluded.
- RSC-03 (confirmed, blocking) — `site/city_report.py:2220–2251`. `_merged` retains only the first crossing's changes. For one study with bike then walk at "Elm Street and Oak Road", latitudes 37.0 and 37.0002, longitude -122, a confirmed Elm Street change at 37.0028, -122 is within 300 m of the walk finding alone. It appears after `attach` and disappears after merging. Reversing the order retains it. Combine both lists, deduplicate and preserve newest-first order.
- Verification: 193 tests passed across test_changes_on.py, test_actions.py and test_share.py, including the briefing print test rerun outside the sandbox after Chrome exited with SIGTRAP. Reproduced the findings separately with synthetic report rows. No issue found with private report addresses.
- Verdict: changes required

## Handoff, round 2

- Tree: `0e4882c89f0e44040cab3ff82afc54d015a70c7f`
- RSC-01, confirmed and fixed: `_names` refuses a name with a capital or a number just before it, unless that is the street's compass point. Test: the Grand Park Avenue case in `test_which_street_a_label_is_about`.
- RSC-02, confirmed and fixed: `_subject` reads each of several streets a label lists between slashes (only before what was done or where it runs, so "from Oak Road/Bay Road" names neither), and `_spellings` allows a missing middle initial. Tests: the slash and Ann B Lee Drive cases. Probe on the real lists: Innes Avenue, Hunters Point Boulevard and Terry A Francois Boulevard are each told of their change, and Mariposa Street, an extent, is not.
- RSC-03, confirmed and fixed: `_merged` joins both crossings' changes, once each, newest first. Test: `test_a_crossing_found_for_both_modes_keeps_the_changes_beside_either`, in both orders.
- Verification: `make lint` and `make typecheck` pass; `tests/test_changes_on.py`, `tests/test_actions.py` and `tests/test_share.py` pass (202). The full `make check` passed on the round 1 tree (3569 passed, 1 skipped) and runs again on this one. The changes told for the ten report cities are the same as in round 1.

## Verdict, report-street-changes-1, round 2

- Tree: 0e4882c89f0e44040cab3ff82afc54d015a70c7f
- RSC-01 resolved. The Grand Park Avenue example now excludes Park Avenue.
- RSC-02 resolved. The configured San Francisco changes match Innes Avenue, Hunters Point Boulevard and Terry A Francois Boulevard while excluding Mariposa Street. All 308 confirmed change groups across the eight configured cities matched at least one listed street.
- RSC-03 resolved. Both crossing orders retain the combined changes once each, newest first.
- Verification: All 202 tests in test_changes_on.py, test_actions.py and test_share.py passed, including the separate Chrome print test. The staged diff reverse-check passed. No new blocking findings.
- Verdict: accepted
