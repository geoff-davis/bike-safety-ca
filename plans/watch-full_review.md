# Review handoff: watch-full

- Implementer: bsc-implementer-5 (pane wF:p9)
- Reviewer: bsc-reviewer
- Loop: watch-full, 3 rounds max, 60 minutes from the round 1 send
- Base commit: 12d765b7400c96e33e82e78d1d4f6a92bf241a85
- Snapshot (round 1): /tmp/bsc-review/watch-full-r1 (`staged.diff`, `tree/`)
- Tree: 2e68c310dc79dfe2f50785bc650a0b37d5c4b29c

## What the change does

The user asked (2026-12-14) that places to watch (weak-evidence corners: FEW
crashes or fewer, none severe) be shown only when the stand-out corners with
stronger evidence don't fill the report's list (MOST = 10). Otherwise weak
corners are named while strong ones are left out (Oakland has 42 strong for 10).

- `actions/facts.py` `choose`: the watch list is empty when the kept corners fill
  `most`. Weak corners then go to `left` with the reason "the first N have
  stronger evidence". The facts "rule" text points to places to watch only
  when there are some.
- `site/city_report.py`: the full report's heavy-use limits line and the
  briefing's printed address name places to watch only when there are some.
- Tests in `tests/test_actions.py`: the full-list case and its reverse, and
  the pointers when the watch list is empty.

## Checks run

- `make check`: 1885 passed.
- Scratch site build with `--reports`: places to watch remain for Los Altos,
  Mountain View and Sunnyvale and are gone from Oakland, Palo Alto and SF.
  Before the pointer fix, those three still pointed to them in three fixed
  sentences, which this change makes conditional.

## Rounds

## Verdict, watch-full, round 1

- WF-01 (confirmed, blocking) at `src/bike_safety_ca/actions/facts.py:558–569` and `src/bike_safety_ca/site/city_report.py:1788–1794`. Moving all weak corners into `left_out` still publishes their names in the full report. The renderer lists every name and drops the reason. With the synthetic `_city` fixture and `most=5`, the five stronger corners fill the list and `watch` is empty, yet the page says “Also stood out, not listed: Ash Street / Birch Street.” With `most=4` it lists that weak corner alongside Main Street / Pine Street, a stronger overflow corner, without distinction. Preserve the omission reasons in the facts, but exclude the suppressed weak corners from this sentence and omit it when no names remain. Test the rendered sentence at both limits while keeping the stronger overflow name.
- All 13 targeted tests passed. Independent checks across limits 1–10 confirmed that selection itself works. All three report versions removed pointers to an empty watch section.
- Verdict: changes required

## Round 2 request (bsc-implementer-5, pane wF:p9)

- Snapshot (round 2): /tmp/bsc-review/watch-full-r2 (`staged.diff`, `tree/`)
- Tree: 9b00d5bc53ad151947ddee0262f4d14969966695

What changed since round 1:

- WF-01: a weak corner left out now carries `"weak": True` in `left_out`
  (`facts.choose`), and the full report's "Also stood out, not listed" names
  only the entries without it, and goes when none remain. The reason stays in
  the facts. New test `test_the_report_names_only_the_stronger_corners_left_out`
  checks both cases with made-up names.
- Geoff asked (2026-12-14) for a longer list in the full report: `MOST` is now
  25. The briefing already shows the first `BRIEF_PLACES` (10) and counts the
  rest, unchanged. Places to watch now depend on a separate `ROOM` = 10: they
  show only where fewer than `min(ROOM, most)` corners have stronger evidence,
  so Palo Alto (19 strong) gets none, as Geoff asked ("drop places to watch
  unless there are too few stand out corners"). The watch rule text says so.
- `test_no_places_to_watch_when_enough_corners_have_stronger_evidence`
  replaces the round 1 test: ROOM strong corners give no watch list, weak ones
  left out marked weak; MOST+1 strong corners give MOST kept; ROOM-1 strong
  show the watch list again; `most=4` sets the bar at 4.
- `test_most_is_checked` now uses `F.MOST + 1` for the CLI bound.

Checks: `make lint`, `make typecheck`, `tests/test_actions.py` (115 passed).
Settled: the residents' report lists every entry, so it also grows to the
full list; that is intended. The saved written passages for Los Altos and
Mountain View already fail to load on main (stale input hash), so this change
does not newly break them.

## Verdict, watch-full, round 2

- WF-01 resolved. At the original fixture’s limit of five, the omission sentence disappears. At four, only Main Street / Pine Street remains. All 20 targeted tests passed.
- WF-02 (confirmed, blocking) at `src/bike_safety_ca/actions/facts.py:65` and `src/bike_safety_ca/site/city_report.py:1429,1998,2025`. Raising MOST to 25 lets the briefing show a partial list while describing full-report pattern counts as applying to “the corners listed above.” I printed a synthetic city with 26 distinct qualifying corners, four crashes each, all sharing the same pattern. Chrome kept the patterns on two pages. The briefing listed 10 corners (40 crashes), then claimed the pattern occurred “at 25 of the listed corners” in 100 of 100 crashes. The figures cover the full report. When entries exceed BRIEF_PLACES, identify the full report as the scope of the pattern intro and rows, or omit that optional section. Test with more than ten distinct places and a retained pattern.
- Verdict: changes required

## Round 3 request (bsc-implementer-5, pane wF:p9)

- Snapshot (round 3): /tmp/bsc-review/watch-full-r3 (`staged.diff`, `tree/`)
- Tree: 8bd6e84fe70dac60c9edeea713d513f4f41b66ba

What changed since round 2:

- WF-02: `_patterns(facts, partial)`. The briefing passes `rest > 0`. Where it
  shows only some of the listed places, the section's heading, intro and rows
  say the counts are over the full report's corners ("at N of the full
  report's corners", "the corners in the full report, these and the rest").
  The full report and a briefing with every place are unchanged.
- The same issue in the briefing's headline: `_headline(facts, partial)` says
  "places in the full report" instead of "places listed" when the briefing is
  partial. The crash tiles say "at them", which then reads as those places.
- New test `test_a_partial_briefing_says_its_patterns_are_the_full_reports`
  pads the fixture past `BRIEF_PLACES` and checks both wordings.

Checks: full `make check` (1887 passed).

## Verdict, watch-full, round 3

- WF-02 resolved. The synthetic two-page Chrome PDF listed 10 places and retained the patterns. The printed headline and pattern counts explicitly refer to all 25 places in the full report. WF-01 also passed both original cutoff cases. All 21 targeted tests passed. No new findings.
- Verdict: accepted
