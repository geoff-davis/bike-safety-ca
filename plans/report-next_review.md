# Review: report-next

## Current state

- Status: complete (accepted in round 3)
- Next action: commit and open the pull request
- Base commit: `99ded12`; snapshot: `/tmp/bsc-review/report-next-r3/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `report-next-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-report-next`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-10T04:16Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria: when a city action report checks
  whether a walking route crossing that the route study scored "no crosswalk"
  or "crosswalk unknown" already has one, only a marked crosswalk *across the
  crossed road* answers it. A crosswalk across a side street within the same
  radius no longer does. A traffic signal still counts. When the OSM cut has
  no per-road data (older cuts), the old any-leg check is the fallback.
  - `facilities.extract()` records `"on": [road names]` for kept nodes and
    crossing ways, from named road ways' node refs.
  - `facilities.crosswalk_on(held, lat, lon, road)`: True / False for a marked
    crossing on `road` within `SIGNAL_M`; None when there is no box, no
    coverage, or no `on` data.
  - `facts.crossed_roads(why)` reads the roads from "crossing X / Y:" reasons;
    `facts.no_crosswalk(text)` matches both "no crosswalk" and
    "crosswalk unknown"; `_crosswalk_check` combines these and `still_priority`
    and `_place` use it (now for every walking crossing).
  - `city_report.py` uses `facts.no_crosswalk`, and keeps "even with the
    marked crosswalks there" wording only when the check says one is there.
- Changed areas and affected producers and consumers: `actions/facilities.py`
  (OSM cut producer), `actions/facts.py` (facts file), `site/city_report.py`
  (report wording). Consumers: the city report page and PDF.
- Pattern inventory: every "no crosswalk" string test in `facts.py` and
  `city_report.py` now goes through `no_crosswalk()`.
- Verification: `make check` | staged tree on 99ded12 | 1472 passed, coverage
  93.38% | slow tests deselected | bsc-implementer-4
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | crosswalk only across side street | `test_only_a_crosswalk_across_the_crossed_road_answers_a_missing_one` | caught | |
  | crosswalk across crossed road | same test | caught | |
  | "crossing X / Y:" parsing | `test_crossed_roads_reads_the_study_s_words` | caught | |
  | cut without `on` data | existing actions tests (old cuts) | caught | falls back to any-leg |
  | no box in OSM dict | monkeypatched actions test | caught | returns None |

- Settled decisions (do not re-report): radius stays `SIGNAL_M` (35 m); the
  walkbike export bug behind this (walkbike-routes #180) is fixed upstream
  separately, and this workaround is trimmed once a post-fix export exists.
- Known limitations and out of scope: `site/cities.yaml` is unchanged; a
  local-only `site/cities-next.local.yaml` is not part of the change.

## Verdict, report-next-1, round 1

Changes required for report-next-1, round 1.

- **RN-01 (confirmed)** — `src/bike_safety_ca/actions/facts.py:663–673` and `src/bike_safety_ca/site/city_report.py:292–298`. A synthetic report crossing with a marked crosswalk across its road at 33 m and 3 other danger points stays listed. The per-road check sets `already: true` at the required 35 m radius, but `existing.marked_crossings` stays false because the general lookup uses 30 m. With no other mapped crossing or control, the renderer passes an empty list to `_and` and raises `IndexError`. Carry the crosswalk evidence from the per-road match through to the crossing's rendered description.
- **RN-02 (confirmed)** — `src/bike_safety_ca/actions/facts.py:666–672` and `src/bike_safety_ca/site/city_report.py:367–372`. With a nearby signal and a marked crosswalk across the side street only, the signal makes `already` true before the crossed road is checked. The crossing on Main Road then reads “even with the a traffic signal and marked crosswalks there.” Keep the signal as qualifying evidence and use the crossed-road result for the marked-crosswalk wording.
- **RN-03 (confirmed)** — `src/bike_safety_ca/actions/facts.py:76–83,681–692` and `src/bike_safety_ca/site/city_report.py:359–362`. A walking crossing with “10,000 vehicles a day (+2); No crosswalk (+1)” and a marked crosswalk across its road stays priority and prints both “No crosswalk” and “even with the marked crosswalks there.” The matcher handles “no marked crosswalk” and “crosswalk unknown” but misses the handoff's “no crosswalk” form. Recognize that form in both filtering and copy.

All 207 tests in `tests/test_actions.py`, `tests/test_facilities.py`, and `tests/test_site.py` passed from the snapshot. A synthetic PBF verified separate road associations for a crossing node and crossing way. Synthetic facts and report cases reproduced the findings above.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/report-next-r3/`; base commit `99ded12`.
- RN-01, RN-02: `_crosswalk_check` no longer returns early at a signal. When
  every crossed road has a per-road answer, the returned `existing` is a copy
  whose `marked_crossings` is the crossed-road result (so the 33 m crosswalk
  is named, and a side-street crosswalk is not), and `already` is signal, or
  signalled crossing, or a crosswalk across the crossed road.
- RN-03: `NO_CROSSWALK_WORDS` adds "no crosswalk"; `no_crosswalk()` is the
  one matcher for filtering and copy.
- Test: `test_the_crossed_road_s_check_sets_what_the_report_says_is_there`
  covers all three cases.
- Verification: `make lint`, `make typecheck` pass; `tests/test_actions.py`,
  `tests/test_facilities.py`, `tests/test_site.py`: 208 passed
  (bsc-implementer-4). The full `make check` runs again before the commit.

## Verdict, report-next-1, round 2

Changes required for report-next-1, round 2.

- **RN-04 (confirmed regression)** — `src/bike_safety_ca/site/city_report.py:362–372`. A walking crossing flagged only for “20,000 vehicles a day (+3)” with a nearby OSM traffic signal now prints “even with the a traffic signal there.” The new check annotates this traffic-only crossing, and the renderer prepends “the” to a phrase that already starts with “a.” Render the signal qualification as “even with a traffic signal there,” while preserving grammatical wording for marked crosswalks and combinations of facilities.

RN-01 through RN-03 are closed. Synthetic report probes confirmed that a 33 m crossing is described without a crash, a side-street crosswalk is omitted when the signal qualifies, and the literal “No crosswalk” reason is recognized by both filtering and rendering. All 208 tests in `tests/test_actions.py`, `tests/test_facilities.py`, and `tests/test_site.py` passed from the snapshot.

## Handoff, round 3

- Snapshot: `/tmp/bsc-review/report-next-r3/`; base commit `99ded12`.
- RN-04: the report now says "even with {found} there", so it reads "even
  with a traffic signal there", "even with marked crosswalks there", "even
  with a traffic signal and marked crosswalks there" and "even with crossings
  at the signal there". Tests updated to the new wording, and a traffic-only
  crossing beside a signal is added to
  `test_the_crossed_road_s_check_sets_what_the_report_says_is_there`.
- Verification: `make lint`, `make typecheck` pass; `tests/test_actions.py`,
  `tests/test_facilities.py`, `tests/test_site.py`: 208 passed
  (bsc-implementer-4).

## Verdict, report-next-1, round 3

Accepted for report-next-1, round 3.

RN-04 is closed. Synthetic report cases read correctly for a traffic signal, marked crosswalks across the named road, a signal and marked crosswalks together, and crossings mapped at a signal. RN-01 through RN-03 remain closed. The report renders the 33 m match, omits an unrelated side-street crosswalk, and recognizes “No crosswalk” in priority filtering. The old-cut fallback also passed.

All 208 tests in `tests/test_actions.py`, `tests/test_facilities.py`, and `tests/test_site.py` passed from the snapshot.
