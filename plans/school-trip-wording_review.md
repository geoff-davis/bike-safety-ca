# Review: school-trip-wording

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `2c52f4d379f30ec7a6e0ee3db48453a5e2317852`; snapshot: `/tmp/bsc-review/school-trip-wording-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `school-trip-wording-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634GPx6NswFzLtFoNN7N`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-12T22:42Z`

## Handoff, round 1

- Tree: `65bfdf8e9cb04e1d3efe1631ac6b081c8e0d2338`
- Tier: Small
- Intended behavior and acceptance criteria (GitHub issue #304): city briefings
  must not say a corner is "Heavily used by children", because the counts are
  modelled school trips, not observations. The badge becomes "High estimated
  school travel." followed by "An estimated N walking and cycling trips to school a
  school day (modelled, not counted)". The opening summary says corners "have high
  estimated school travel, each with an estimated 50 or more walking and cycling
  trips to school a school day on modelled routes" (all four plural forms). The
  method note's label, the advocate page's Safe Routes step and its download note,
  and the facts' `watch_visit` action text use the same term. The threshold
  (`HEAVY_SCHOOL_TRIPS`, 50) and the trips-per-school-day metric are unchanged;
  nothing infers unique children.
- Changed areas: `site/city_report.py` (`_by_children`, `_limits`, opening
  summary), `site/advocate_report.py` (two strings), `actions/facts.py`
  (`watch_visit` text), tests `test_actions.py`, `test_city_summary.py`.
- Pattern inventory: every user-visible "heavily used by children" in
  `src/bike_safety_ca/site/` and `actions/facts.py` is changed. Not changed on
  purpose: internal names (`heavy_children`, `children_first`), docstrings and
  comments, and the LLM narrative path (`actions/narrative.py` fact text
  "heavily used by children, by modelled school trips a day",
  `narrative_prompt.md`, `narrative_reviewer.md`); see limitations.
- Verification: `make check` | staged tree above | 1839 passed, lint and types
  clean | none | bsc-implementer-4. Also rendered a briefing body from a real
  city's facts with the new code and read every school-travel line (not quoted
  here): all say "estimated" before the number.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Above threshold, badge, no map link | test_actions badge asserts | caught | "estimated" before count |
  | Above threshold, badge links to map | test_actions link assert | caught | |
  | Below threshold (`heavy_children` False) | new assert, no badge | caught | |
  | Missing route data (`routes` = {}) | new assert, no badge | caught | |
  | Opening: one / all / one of / some / none | test_city_summary | caught | |

- Settled decisions (do not re-report): wording "High estimated school travel"
  is the issue's suggestion, chosen by Geoff; "modelled" keeps the site's
  current spelling (a US-English sweep is #315).
- Known limitations and out of scope: the `watch_visit` text is stored in each
  city's facts file, so pages change after `report` reruns. The LLM narrative
  fact text is left as is because changing it changes the narrative input hash
  and drops every stored narrative until it is rewritten by the model; that is
  a separate change. Print layout is untouched (wording only).
- Reviewer: please end with the template line `- Verdict: accepted` or
  `- Verdict: changes required`, naming round 1.

## Verdict, school-trip-wording-1, round 1

- STW-01 (confirmed, blocking) at `src/bike_safety_ca/site/advocate_report.py:43` and `:160`. The advocate page describes the download as showing high estimated school travel, but the linked `corner-counts.csv` still outputs `heavily_used_by_children=yes` for a corner whose flag comes from modelled trips. I reproduced this in the CSV writer with a made-up qualifying corner. Give the public column the new meaning and retain the current yes, no, and group values.
- STW-02 (confirmed, blocking) at `src/bike_safety_ca/actions/facts.py:127` and `src/bike_safety_ca/actions/narrative.py:181`. A city's regenerated facts can change the narrative input hash through `next_steps[].text`, even with the narrative-specific wording left alone. I reproduced this with a made-up place to watch above the threshold. Changing only `watch_visit` text made a previously accepted narrative fall out of the optional writer path. The default site build has the writer disabled. Keep the cached narrative valid across this wording-only change.

The reverse staged-diff check and 236 targeted actions, city-summary, and site tests passed.

- Verdict: changes required

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/school-trip-wording-r2/`
- Tree: `e71d9ca32b7ed7efd4b7c7f6f20e6690fcee4a1d`
- STW-01 fixed: the advocate CSV column is now `high_estimated_school_travel`,
  with the same values (yes, no, "not judged for a group of corners");
  `test_actions.py` checks it under the new name.
- STW-02 fixed: `actions/facts.py` is back as on main, so `STEPS["watch_visit"]`
  and every facts file keep their words and the narrative input hash does not
  change. The city page shows the step through `city_report.SHOWN_STEPS`, by step
  id, with "places to watch with high estimated school travel". New asserts in
  `test_the_report_page_is_written_from_the_facts_alone`: the facts' text is
  unchanged and the page shows the new words and no "used by children".
- Checks: `make lint`, `make typecheck` clean; `pytest tests/test_actions.py
  tests/test_city_summary.py tests/test_narrative.py tests/test_report_edits.py`
  256 passed.
- Reviewer: please end with `- Verdict: accepted` or `- Verdict: changes
  required`, naming round 2.

## Verdict, school-trip-wording-1, round 2

- STW-01 resolved. The synthetic CSV used `high_estimated_school_travel` and retained the qualifying, non-qualifying, and group classifications.
- STW-02 resolved. The generated watch step matched the previously cached facts, and the optional writer loaded the accepted narrative. The city report rendered the new wording and the place reference from those same facts.

The reverse staged-diff check and all 380 targeted actions, city-summary, narrative, report-edit, and site tests passed on the supplied snapshot.

- Verdict: accepted
