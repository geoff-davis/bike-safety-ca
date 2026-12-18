# Review: report-words

## Current state

- Status: complete (accepted in round 3)
- Next action: commit and open the pull request
- Base commit: `a66f482`; snapshot: `/tmp/bsc-review/report-words-r3/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `report-words-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-report-words`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-10T05:46Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria (city action report's route lines):
  1. A route study's priority street reads "finds a hard street for walking on
     Main Street (First Avenue to Second Avenue): reason, reason and traffic at
     35 mph or faster." in place of "flags a street for walking (...)". The
     findings section defines "hard street" beside "hard crossing" (3 or more
     danger points along it: cycling 3 / 5 for stress level 3 / 4; walking,
     points for no known sidewalk by traffic, 1 more at 35 mph or faster;
     from walkbike-routes `exposure_rules.py`).
  2. Crossings and streets add "It is on about N people's modelled routes."
     from the facts' existing `people` figure (none printed when 0 or missing).
  3. A barrier change OpenStreetMap already shows (`facts.already_there`, the
     existing `ALREADY` rule) is left out: on corner cards, and city-wide,
     where the run's next change of that kind by rank takes its turn (was:
     only rank 1, printed with "already maps ... check on site").
  4. On a corner card, priority places are de-duplicated by mode rather than
     run (a child's and an adult's cycling model saying the same of one spot
     are one line), and two stretches of one street with the same name and
     reasons read as one line: "(2 stretches: map 1, map 2)", each stretch
     keeping its own map link, people "up to about" the most of them.
     This deliberately changes CRL-05's "both said" to one line with both
     links (test updated).
- Changed areas: `actions/facts.py` (`already_there`, `route_findings`,
  `_route_items`), `site/city_report.py` (`_routes`, `_place`,
  `_hard_street`, `_people`, findings text). Consumers: report page and PDF.
- Verification: `make check` | staged tree | 1475 passed | bsc-implementer-4.
  Los Altos and Mountain View reports rebuilt locally and read.
- Settled decisions (do not re-report): wording asked for by the user's
  coordinator; the street rule omits the studies' "busiest share" clause, as
  the crossing definition already does.

## Verdict, report-words-1, round 1

Changes required for report-words-1, round 1.

- **RW-01 (confirmed)** — `src/bike_safety_ca/site/city_report.py:289–305,415–437`. “Main Street: First Avenue to Second Avenue” and “Main Street: Second Avenue to Third Avenue” from the same study and mode with identical reasons still print as two hard streets. The grouping key includes the entire label, including the span. Group by street name and retain the two spans' own map links without describing the group as just the first span.
- **RW-02 (confirmed regression)** — `src/bike_safety_ca/site/city_report.py:268–284`. A cycling street in the child run and a cycling crossing in the adult run at the same point with the same reason text collide. The card drops the crossing and its link, although the two runs made different kinds of findings. Include the finding kind in the duplicate key.
- **RW-03 (confirmed regression)** — `src/bike_safety_ca/actions/facts.py:359,817–825`. A signal recommendation with no `rank` defaults to 0. In a synthetic export with both that recommendation and a rank-1 signal in the same run, the unranked recommendation displaces rank 1. The prior city-wide selection ignored it. Limit the fallback to positively ranked changes.
- **RW-04 (confirmed)** — `src/bike_safety_ca/site/city_report.py:430–437`. Two merged stretches produce “2 stretches” from `len(stretches)` even with no corresponding entry in the facts file's figure registry. This factual count has the same traceability requirement as the other report counts. Record the grouped stretch count in the facts and render it by figure ID.

All 210 tests in `tests/test_actions.py`, `tests/test_facilities.py`, and `tests/test_site.py` passed from the snapshot. Synthetic cases reproduced the findings and confirmed that a mapped rank-1 recommendation is omitted from the card and replaced by the eligible rank-2 recommendation in the city-wide list.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/report-words-r3/`.
- RW-01, RW-04: grouping moved into the facts (`facts._stretches`, called by
  `_route_items`). Stretches group by study, mode, street name
  (`facts.street_name`: before ": " or " near ") and reasons without points.
  The merged item carries `stretches` (each stretch's study, run, mode, tag,
  where) and `stretch_count`, a registered figure; the report prints it with
  `facts.text`. Stretches with different spans read "Main Street (2 stretches:
  A to B, B to C)", each span linked to its own spot; stretches labelled alike
  keep the label and list "map 1, map 2". The report's own merge is removed.
- RW-02: the duplicate key (facts and report) includes the finding's kind.
- RW-03: city-wide, a change with rank below 1 is passed over.
- CRL-05's test is back to two lines for places set directly on the page
  input (the page does not merge; the facts do).
- Tests: `test_alike_stretches_of_one_street_are_one_item`,
  `test_an_unranked_change_never_takes_a_ranked_one_s_turn`.
- Verification: `make lint`, `make typecheck` pass; `tests/test_actions.py`,
  `tests/test_site.py`, `tests/test_facilities.py`: 212 passed
  (bsc-implementer-4). Reports rebuilt and read.

## Verdict, report-words-1, round 2

Changes required for report-words-1, round 2.

- **RW-01 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/facts.py:791–793`, `src/bike_safety_ca/site/city_report.py:70–80,417–426`. The two distinct spans now group by street name and both labels appear. Their map links disappear even when the study map is registered in the facts. The producer copies each stretch's tag and run but drops its latitude and longitude, which `routes_link` requires. Keep each stretch's coordinates and verify that the rendered grouped line contains a separate map link for each span. The adjacent crossing in the synthetic case still links normally.

RW-02 through RW-04 are closed. A crossing and street at the same spot both render, a missing rank no longer displaces rank 1, and the report reads the stretch count from the facts' figure registry. All 212 tests in `tests/test_actions.py`, `tests/test_facilities.py`, and `tests/test_site.py` passed from the snapshot.

## Handoff, round 3

- Snapshot: `/tmp/bsc-review/report-words-r3/`.
- RW-01: each stretch keeps its `lat` and `lon`, so `routes_link` links every
  span. The test registers a study page and checks one link per stretch
  (S1, S2) in the grouped line. In the rebuilt Mountain View report, the
  Calderon Avenue line links map 1 and map 2 to their own spots.
- Verification: `make lint`, `make typecheck` pass; the three test files:
  212 passed (bsc-implementer-4).

## Verdict, report-words-1, round 3

Accepted for report-words-1, round 3.

RW-01 is closed. Synthetic facts produce one street line with separate map links carrying each stretch's tag and coordinates. I verified the links for two different span labels and for the “map 1” and “map 2” labels when the spans match. The adjacent crossing keeps its own link. RW-02 through RW-04 remain closed.

All 212 tests in `tests/test_actions.py`, `tests/test_facilities.py`, and `tests/test_site.py` passed from the snapshot.
