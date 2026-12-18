# Review handoff: reports-sv-oak

- Implementer: bsc-implementer-5 (pane wF:p9)
- Reviewer: bsc-reviewer
- Loop: reports-sv-oak, 3 rounds max, 60 minutes from the round 1 send
- Base commit: 057eee36e416a11b038372e5619b47476f5efd05
- Snapshot (round 1): /tmp/bsc-review/reports-sv-oak-r1 (`staged.diff`, `tree/`)
- Tree: 8905d8e89f54a3472ea0970e0a537e4bc3533381

## What the change does

Turns on the printable city report set for Sunnyvale and Oakland, as Los Altos,
Mountain View and Palo Alto have (staff report, two-page briefing, residents'
report). Config only, no code:

- `site/cities.yaml`: `report: true` for `oakland` and `sunnyvale`.
- `config/reports/advocate.yaml`: the residents' version's contacts for both
  cities (advisory commission, council, Safe Routes to School page), found by
  web search on 2026-12-13; the file's existing note says to check them by hand
  before a report goes out.
- `config/plans/plan_sources.yaml`: each city's plan (Sunnyvale ATP 2020,
  Oakland bike plan 2019) with its public URL and the PDF path that
  `plan_items extract` would read. No `pages:` entries yet, and no items file
  exists for either city, so the reports give no plan references until a plan
  reading is approved and run (it costs money and waits on the user).

## Checks run

- A scratch site build with `--reports` wrote `report/index.html`,
  `briefing.html`, `advocate.html` and `corner-counts.csv` for both cities with
  no error; the opening summaries read correctly (6 places for Sunnyvale, 10 for
  Oakland, school-travel and city-line sentences present). Build deleted.
- `make check`: 1883 passed.

## Settled decisions

- `hold_brief_details` is not set for the new cities (it holds Los Altos and
  Mountain View briefings back for their own open checks, #321 and #322).
- Paid plan extraction is not part of this change.

## Rounds

## Verdict, reports-sv-oak, round 1

- No blocking findings. Both city switches and plan sources loaded. With synthetic inputs, each city produced the staff report, briefing, residents’ report and counts CSV. All 11 targeted tests passed. Live municipal URLs and external PDFs were outside the snapshot review.
- Scope clarification for the handoff’s “no plan references” statement. The residents’ reports already link to each city’s plan through `advocate_report.py:274–292`. They omit project and page references until matches are available. Verified for both cities.
- Verdict: accepted

## Round 2 request

- Snapshot: /tmp/bsc-review/reports-sv-oak-r2 (`staged.diff`, `tree/`)
- Tree: 0acf867a4028115d0f43c20a877c2a8452983503
- Change since round 1: the user asked for San Francisco too.
  - `site/cities.yaml`: `report: true` for `san-francisco`.
  - `config/reports/advocate.yaml`: San Francisco's residents' contacts. No
    committee, because the Board of Supervisors' Bicycle Advisory Committee has
    been inactive since 2026-06-29 (sf.gov). The council is the Board of
    Supervisors, and Safe Routes is SFMTA's program. `committee` is optional in
    `advocate_report.py` (line 235).
  - `config/plans/plan_sources.yaml`: SF's 2025 Biking and Rolling Plan (main PDF, SFMTA URL).
- Correction to "Settled decisions": the user has since approved the paid plan
  reading for Oakland and Sunnyvale. It writes `data/plans/<city>_plan_items.json`
  in the main checkout, which is not committed, and it changes no file in this
  change.
- Checks: a scratch build wrote all four report files for San Francisco (7
  places; the residents' version names the Board of Supervisors). `make check`:
  1883 passed.

## Verdict, reports-sv-oak, round 2

- SVO-01 (confirmed, blocking) at `site/cities.yaml:191–193` and `src/bike_safety_ca/site/city_report.py:2014–2015,2027`. Enabling San Francisco exposes a school-specific promise in both the screen link and printed address. Its only configured study is sf_stations. With synthetic station-only facts the full report showed routes to stations while the briefing twice promised “routes to school.” Use destination-neutral wording such as “modeled routes” in both links or derive the wording from the studied destinations. Cover a station-only briefing.
- SVO-02 (confirmed, nonblocking) at `src/bike_safety_ca/site/advocate_report.py:249–252`. The new residents’ page starts with “Speak at a San Francisco Board of Supervisors meeting” and then calls the body “The council”. Use a consistent name or neutral wording in the follow-up sentence.
- All 11 targeted tests passed. Synthetic builds generated all four files for each city and correctly omitted the committee for San Francisco. Live URLs, external PDFs and paid extraction were outside the snapshot review.
- Verdict: changes required

## Round 3 request

- Snapshot: /tmp/bsc-review/reports-sv-oak-r3 (`staged.diff`, `tree/`)
- Tree: 618ecb5ae8e22242b78dd06382ce8cf765e65563
- SVO-01: both briefing pointers to the full report now say "modeled walking
  and biking routes" (on screen) and "modeled routes" (printed address) in
  place of "routes to school", in `city_report.py`. The places-to-watch line
  already names the studied destinations itself. Covered in
  `tests/test_actions.py::test_the_briefing_keeps_the_reports_essentials`.
- SVO-02: the residents' page no longer calls the body "The council" after
  naming it. It now says "Nothing is decided on it that night".
- New since round 2: the user approved reading SF's plan appendix, so SF's
  `plan_sources.yaml` entry now names the 445-page appendix (its SFMTA URL
  and PDF), which names the places. The 48-page main plan names almost none.
- Checks: `make check` 1883 passed. `pytest tests/test_actions.py -k briefing` 3 passed.

## Verdict, reports-sv-oak, round 3

- SVO-01 and SVO-02 resolved. Both briefing links use destination-neutral wording with station-only facts. The residents’ page consistently identifies the Board of Supervisors and links to the configured San Francisco appendix. All three synthetic builds produced all four expected files. All 15 targeted tests passed, including Chrome printing. No new findings. Live URLs, external PDFs and paid extraction were outside the snapshot review.
- Verdict: accepted
