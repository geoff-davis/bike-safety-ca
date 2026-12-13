# Review: residents-link

## Current state

- Status: complete (accepted in round 2)
- Next action: bsc-reviewer reviews round 2
- Base commit: `7d560f0`; snapshot: `/tmp/bsc-review/residents-link-r2/`
- Open findings: none; round 2 widens the change at Geoff's request
- Decisions needed from the user: none

## Loop

- Loop ID and round: `residents-link-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-residents-link`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-13T17:14Z`

## Handoff, round 1

- Tree: `2791ed1fd278f6aac304e996452960416c801f98`
- Tier: Light
- Intended behavior and acceptance criteria: Geoff asked for the residents' version of a
  city report (`<city>/report/advocate.html`, written by a `--reports` build for cities
  `config/reports/advocate.yaml` lists) to be linked from the city's page; it was linked
  from nowhere. The city page's "Preparing for a meeting?" list gains "For residents:
  places to raise with the city, and how", after the full report's link, only when the
  build wrote that city's residents' page (checked on disk, like the briefing).
  `city_page` takes `residents` (its address, "" for none).
- Changed areas: `site/build.py` (`city_page`, the build's city loop), `tests/test_site.py`.
- Verification: `make check` | staged tree | 1876 passed, lint and types clean |
  bsc-implementer. A scratch `--reports` build of Los Altos, Mountain View and Palo Alto
  (deleted) showed the link on Los Altos and Mountain View and not on Palo Alto, which has
  no residents' version. A build without `--reports` writes no report and links none, as
  before.
- Tests: `test_reports_only_when_asked`-style build test (the one asserting the plainville
  report) now checks the residents' link on the city with one and its absence on the other;
  the briefing test checks no link when no residents' page was written.
- Settled decisions: the reports stay out of the public build (`make site`) until
  their remaining source checks (#321, #322) are done; this change does not alter that.

## Verdict, residents-link-1, round 1

- No blocking findings. The meeting list links to the residents’ page immediately after the full report when the build writes both. The link stays absent for cities without that page and for builds without reports. All 13 targeted site tests passed.
- Verdict: accepted

## Handoff, round 2

- Tree: `35bf6642937dbcd56b6d5d0cdb36fb42addb7ac1`
- Snapshot: `/tmp/bsc-review/residents-link-r2/` (staged.diff is the whole change against the base)
- Why another round: after round 1 was sent, Geoff asked for three more things in the same
  change; round 1's acceptance covers only the link.
  1. A residents' version for Palo Alto: `config/reports/advocate.yaml` gains Palo Alto's
     entry (its Pedestrian and Bicycle Advisory Committee, council, and Safe Routes to
     School program, with the city's own addresses for them). Nothing else switches it on.
  2. The two-page briefing and the full report in the city page's printable list: they
     come first in `#prints`, the briefing with "PDF, <size>" (`briefing_size`, measured
     by the build from the printed file) or, where no browser printed it, as a page; the
     full report as "web page, prints from your browser". The heading becomes "Printable
     reports, maps and lists", and the line under it drops "PDFs", only for a city with a
     report; other cities keep the old heading and line (the test at
     `tests/test_site.py:277` still holds).
  3. The reports more prominent: `_reports_box` puts a visible "Reports on its priority
     corners" box under the page's buttons, above the on-page nav: the briefing (where
     written), the full report and the residents' version (where written), each with one
     line on what it is. The folded "Preparing for a meeting?" list no longer repeats the
     report links (round 1's residents' link included) and instead points to the box
     (`#reports`). Style in `style.css` (`section.reports`).
- Changed test expectations: the briefing test asserted the meeting list's "Print the
  two-page briefing on its priority corners" and "Read the full report" links. Those links
  moved to the box on purpose, so it now asserts they are not repeated there and that the
  list points to `#reports`. Round 1's residents' link assertion likewise moved to the box.
- Verification: `make lint`, `make typecheck` clean; `tests/test_site.py`,
  `tests/test_actions.py`, `tests/test_city_summary.py`: 262 passed. A scratch build of the
  three cities with printing on (deleted): Palo Alto now writes `advocate.html` and
  `corner-counts.csv`, its residents' page names the committee, council and Safe Routes
  program; the box shows all three reports on Los Altos, Mountain View and Palo Alto;
  the prints list starts "Two-page briefing … PDF, 365 KB", "Full report … web page".
  Screenshots at 1100 px and 390 px: the box sits under the buttons and wraps cleanly.
  Full `make check` runs again before the commit.

## Verdict, residents-link-1, round 2

- No blocking findings in the expanded change. Verified that Palo Alto’s contacts load, the visible reports box handles PDF, HTML and absent briefings, and the printable list puts the briefing and full report first where available. All 24 targeted tests passed, including the Chrome print test on rerun outside the sandbox. Live municipal URLs were outside the snapshot review.
- Verdict: accepted
