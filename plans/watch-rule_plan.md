# Watch rule for changed corners (design, 2026-12-18)

Stacked on PR #434 (branch no-before-after). Branch watch-rule, worktree
../bike-safety-ca-watch-rule. Implementer bsc-implementer-3.

Geoff approved (project chat, 7:22–7:28 AM PT): changed corners go on the watching
list for a set time with a dated note, not ranked or judged; a visible "still seeing
crashes" flag; afterwards ranked again on the record since the change. Window check
(scratchpad window_check/results.md): 4 years recommended; coordinator said build 4
years (a setting), flag = the listing test on the watching years, serious crash as a
separate dated line. Geoff may still pick 3 years or serious-crash-as-flag.

## Rule

1. Note-only changes (paint only, project ends here): unchanged, corner keeps its rank
   with the dated note (state noted, reason = note_only).
2. Latest confirmed physical change under `watch_years` (default 4, city config) old:
   state watching, reason "watch_years". Replaces too_soon/fewer/no_lower/unmeasured
   and the share test (which stays in rough_change as a tool, not deciding).
3. While watching: flag "still seeing crashes" when the corner's bike crashes in the
   usable months since the change pass the listing test (crash_history.unusual:
   chance_above >= 0.90 and >= 2 crashes), with the ranking's background scaled to
   those months by the share of the city's bike crashes that fell in them.
   Separately, a fatal or severe-injury bike crash since the change gives the dated
   line "A serious crash was recorded here in <year>." (not the flag).
4. At `watch_years` or older: the same test on the months since the change decides:
   passes -> stays ranked (noted, reason "listed_since"); fails -> off the list
   (state "cleared": not shown on the ranked list or the watching list). No usable
   month since -> stays watching (reason "no_record").
5. Usable months: as rough_change already counts them (flagged agency-years out, gap
   months after the change out, late-filing months out).
6. Prior shape per corner recovered from the ranking CSV (background, expected,
   observed, spread_power), as window_check/analyse.py lines 33-39 do.

## Readers see

- Watching list: corner, what was changed and when, and when flagged
  "Still seeing crashes" (no counts); the serious-crash line when present.
- Map pop-ups / corner pages: same words.
- Write-up step 1 rewritten to this rule.

## Still to do

- rough_change: standing() rewrite, watch_years setting, flag + serious + rerank.
- ranking CSV read in rough_change main (city output folder).
- report/changed.note, city_report._changed_watching, facts: flag + serious line.
- tests, docs, run on today's data (per-city counts, corners that change state vs
  main), Codex loop.
