# Review: docs-stale

## Current state

- Status: complete (accepted in round 2)
- Base commit: `74ef96c`; snapshot: `/tmp/bsc-review/docs-stale-r2/`

## Loop

- Loop ID and round: `docs-stale-1`, round 2 of at most 3
- Implementer: `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-docs-stale`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Expires (UTC): `2026-12-18T20:50Z`

## Handoff, round 1

- Tree: `4a0d20cb6ce31f60678966a0053c571d3fb61217`
- Intended behavior: wording only, no behaviour change. Text that still described the
  rule set aside on 2026-12-18 as current, now says what the watching rule (#435,
  `rough_change.watch`) does: a physical change is watched four years, then the record
  since gets the list's test; paint-only changes stay listed; no page shows
  before-and-since counts. Files: the site's street-data and approach pages, docs/guide.md
  (two passages), config/los_altos.yaml comment, and comments, docstrings and two
  `--help` strings in config.py, before_after.py, facts.py, rough_change.py and
  movement_map.html (a JS comment only; nothing the page draws changed, so no browser look).
- Check: each new sentence is true of the code at the base commit (`watch`, `standing`
  kept as `share_state`, `_redesign` showing no counts, `judge_by_share` read only for
  the share comparison), and nothing else changed.
- Verification: `make check` | 2210 passed | bsc-implementer-3.

## Verdict, docs-stale-1, round 1

- The diff reverse-checks. The four Python syntax trees match after excluding docstrings and help values. The map and YAML edits are comments only. The new help correctly limits the comparison switches to the legacy calculation, and site/city_report.py:224–241 shows no before-and-since counts.
- DS-01 (confirmed, blocking), site/methods/approach.md:38 and site/street-data.md:48. The approach page describes two lists, then says a physically rebuilt corner is watched “instead of ranked.” A corner on both lists remains ranked on Risky intersections (site/build.py:675–678, report/__main__.py:429–431). The street-data paragraph also promises the list will avoid already changed corners even though paint-only and returning corners stay eligible. Name “More crashes than similar intersections” on both pages. Explain that the since test determines whether an otherwise eligible corner returns and that it stays watched if the test cannot run. I reproduced watching/no_record at 48 months with no usable record.
- DS-02 (confirmed, blocking), docs/guide.md:1371–1372. A planned last change does not count from likely_done_by. For Jardin Drive the planned month is 2024-08 and likely_done_by is 2024-12 (config/streets/changes.yaml:29–32). A September crash belongs to the last period because actions/facts.py:1950–1968 uses month. The later date is retained as metadata and sets the map event's end (report/events.py:254–255). Remove the sentence or explain the distinction.
- DS-03 (confirmed, nonblocking), checks/rough_change.py:90–95. The revised historical comment says a lower figure took an older corner off the list. With 20/100 before and 19/100 since over 36 usable months, standing returned noted/no_lower. Specify a drop exceeding the configured margin (default 10%) with enough usable months.
- Snapshot note: the full tree including the handoff hashes to 0159d729d5359cfe41ea1c8818f1d19a9fa1af43. I could not independently reproduce the recorded 4a0d20c. Please record the next tree before appending the handoff's own hash and identify any handoff-only difference.
- Verdict: changes required

## Handoff, round 2

- Tree: `addb046806daa04bb0e86ea30ba745cd5282cfa1`, taken with this handoff file left out of the index (the merge script
  leaves it out too). Round 1's tree was taken with a placeholder line in it, so it
  could not be reproduced; that was the only difference.
- DS-01: both pages now name the “More crashes than similar intersections” list, say
  the record since decides whether a corner comes back, that it stays watched when that
  cannot be measured (approach page), and that paint alone does not take a corner off.
  The street-data page no longer says the priority list avoids changed corners.
- DS-02: the guide now says a planned change's crashes split at its planned `month`,
  and `likely_done_by` is kept and sets the end of the change's map mark.
- DS-03: the history comment now says "by more than the margin (10%), with at least
  `MIN_SINCE` usable months since".
- Verification: `make lint`, `make typecheck`, `pytest tests/test_site.py
  tests/test_rough_change.py` (212 passed) | bsc-implementer-3.

## Verdict, docs-stale-1, round 2

- Tree: addb046806daa04bb0e86ea30ba745cd5282cfa1
- DS-01 resolved. Both pages identify the affected list. The approach page explains continued watching without a usable record. I confirmed the missing-record and paint-only cases with watch.
- DS-02 resolved. The guide matches the planned month boundary in facts.py and the map event end in events.py.
- DS-03 resolved. With a before share of 20/100, standing retained 19/100 and 18/100 and flagged 17/100, confirming the strict 10% margin.
- Reproduced the recorded tree excluding this handoff and reverse-checked the diff. The four Python syntax trees match after excluding docstrings and help text. No open findings.
- Verdict: accepted
