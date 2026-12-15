# Review: report-plain-wording

## Current state

- Status: complete (accepted in round 3)
- Next action: bsc-reviewer reviews round 1
- Base commit: `8533582b417f1aef95a46fae6b15c06e4517c06a`; snapshot: `/tmp/bsc-review/report-wording-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `report-plain-wording-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-report-wording`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-15T02:45Z`

## Handoff, round 1

- Tree: `c664f095ff89baa314df8d7815670be8c03f6594`
- Tier: Standard
- Intended behavior and acceptance criteria: a plain-language rewrite of the city report wording (full report, two-page briefing, residents' page, next steps, facts text and the narrative model's instructions) for a city council and staff audience, after a test reader found it hard going. Every fact and number is kept; only how it is said changes. Approved decisions: "intersection" for corner in sentences; compare with "similar intersections" (defined once); drop "stand out", "typical", "rest on", "recorded minus typical"; order explained as "Each serious or fatal crash counts double" only while SEVERE_WEIGHT is 1 (else "adds N more"); "difficult crossing/street" for hard crossing/street; miles and feet for km and m; the period said once per section ("from 2015 into December 2026"); "Suggested next steps" each led by the places it covers; "on the boundary with <city>" for "city line"; estimates of 10 or more as whole numbers, under 1 as "fewer than 1 (about 0.4)"; a "Readers and style" section in narrative_prompt.md, PROMPT_VERSION 8, MODEL unchanged. Wording bugs fixed: "involved a no other party" (new `movement.conflict_clause`), a briefing step citing a section not on the page, steps saying "the corner"/"here" for lists, "2 of them are also a stand-out corner", "pass through each school day" with no place, "Six" in words, the full report labelled "Bike safety briefing", plan names without "the".
- Changed areas: `site/city_report.py`, `site/advocate_report.py`, `actions/facts.py`, `actions/narrative.py` (word checks accept new terms), `actions/narrative_slots.py`, `actions/narrative_prompt.md`, `actions/narrative_reviewer.md`, `report/movement.py`, `report/ranking.py`; tests updated for the new wording. Also two notes files, `plans/report-wording_codex.md` (your earlier recommendations) and `plans/report-wording_fable.md` (draft pairs).
- Please check above all: numbers unchanged in meaning (rounding, the "counts double" condition, miles conversions, "fewer than 1"); the narrative checker still enforces what it did (required labels, slot checks) under the new terms; nothing claims more than before (estimates vs recorded, "(modeled, not counted)", "weaker evidence").
- Verification: `make check` | staged tree above | 1970 passed | slow tests skipped | bsc-implementer-5. Site built with --reports from the real outputs into a temporary folder (not in the snapshot): all 10 briefing PDFs still 2 pages; Berkeley's briefing and full report read as intended.
- Settled decisions (do not re-report): the wording choices listed above; the crash map page (movement_map.html) and site/methods pages are not part of this change; written passages are redrafted after merge (until then the template wording shows, as the prompt hash changed).
- Known limitations and out of scope: "Streets to study" lengths count each carriageway of a divided street (`checks/corridors.py::piece_lengths`); the page now says "miles of mapped roadway" and explains it; fixing the length would change a model input and needs a refit, so it is separate. Route-study labels such as "(55 sections)" unchanged. CSV column keys unchanged.

## Verdict, report-plain-wording-1, round 1

- RPW-01 (confirmed, blocking) in `site/city_report.py:1429–1435,1468` and `actions/facts.py:1573–1576`. The overlap counts intersections meeting both screening thresholds (at least two crashes and at least 90% probability, `model/crash_history.py:113–121`). With one recorded crash against 0.5 for similar intersections and no qualifying rows, `_also(0, "0")` says none had more crashes. The recorded count exceeds 0.5. Say how many met the screening criteria, including in the zero case and the fact unit.
- RPW-02 (confirmed, blocking) in `actions/narrative.py:336`. With one corner whose only member has `on_city_line=False`, `accept` accepts the summary “{corner.1} is on the city boundary.” citing only corner.1. Removing “boundary” from the general vocabulary restores the unsupported-word rejection. Tie the boundary claim to the named place's city-line fact and test both values.
- RPW-03 (confirmed, blocking) in `actions/narrative_slots.py:66–72`. The catch-all label turns different estimates into a single similar intersection's count. For a three-intersection corridor, `accept` renders “{corridor.1} had {corridor.1.bike_crashes}, against {corridor.1.typical_crashes}.” with “about 11 bike crashes that a similar intersection would usually have” for the sum across all three (`actions/facts.py:859–865`). It also accepts “There were {risk.1.typical_crashes}.” with that same comparison label even though the estimate includes the intersection's own crashes (lines 1556–1562). Give corridor totals and own estimates distinct labels or reject unsupported slots.
- RPW-04 (confirmed, blocking) in `actions/narrative.py:210–211`, `actions/facts.py:203–207,859–864` and `site/city_report.py:291–297,2134–2139`. For one listed place with 10.54 expected crashes, the entry says “about 11” but the summary rounds to 10.5 first and says “about 10”. At 0.951 the stored 0.95 makes the entry say “fewer than 1 (about 1.0)”. Use one rounding decision from the same precision for the displayed estimate and its qualifier, including the total.
- The staged diff matched the snapshot. All 327 tests in test_actions, test_city_summary, test_narrative, test_report_edits and test_report_ranking passed. I used synthetic examples for the additional checks.
- Verdict: changes required

## Handoff, round 2

- Tree: `23b9baed12059e29a37422d99ec818430d8847c2`; snapshot `/tmp/bsc-review/report-wording-r2/`
- RPW-01: `city_report._also` now says how many of the listed intersections met the main list's test (at least `crash_history.UNUSUAL_CRASHES` bike crashes and more than chance is likely to explain), including "None of the intersections below met that test."; the `risk.standout` fact unit says the same. An unlisted full-report row that met it says "It also met the main list's test."
- RPW-02: "boundary" removed from the general vocabulary; a cited place lends "on the city boundary" / "on the boundary with <neighbor>" only when one of its intersections has `on_city_line` (neighbor in `shared_with`); new `_boundary_ok` refuses "boundary", "city line" or "city limits" unless every cited listed place or place to watch is on the line (next steps exempt: they repeat their step's words). Prompt states the rule.
- RPW-03: corridor and city totals render "… that similar intersections would usually have in total"; `risk.N.typical_crashes` renders "… in the model's estimate for this intersection over the same years"; the single-intersection label only for `corner.N`, `corridor.N.corner.M`, `watch.N`; any other `*typical_crashes` id has no label, so its slot is refused.
- RPW-04: facts store estimates unrounded; words come from `about()` on the same value; the summary total is the plain sum worded once; `_small` decides "fewer than 1" from the number shown (0.951 reads "about 1.0").
- Tests added: test_city_summary (rounded once for place, total and qualifier; model list's count of the main test), test_narrative (boundary only where the facts put it, both values; each kind of estimate says which it is), test_actions (stored as computed, group's is a total; no overlap is not "no intersection with more crashes"). No existing expected values changed.
- Verification: `make check` | tree above | 1976 passed | slow skipped | run by the implementer.

## Verdict, report-plain-wording-1, round 2

- RPW-01 through RPW-04 resolved. The overlap now counts intersections meeting the test, unsupported boundary claims are rejected, and corridor totals and own estimates have distinct labels. Both the entry and total show about 11 for 10.54. The estimate 0.951 displays as about 1.0 without a contradictory qualifier.
- The staged diff matched the snapshot. All 333 targeted tests passed across test_actions, test_city_summary, test_narrative, test_report_edits and test_report_ranking. The synthetic two-page print test passed on rerun outside the sandbox after Chrome stopped with SIGTRAP.
- No blocking findings. The checker still allows a qualitative crossing description based on a place citation alone, as it did with “hard crossing” before this wording change.
- Verdict: accepted

## Handoff, round 3

- Tree: `9d1d270cb6d4de370e89b7389691649f74cd1c1d`; snapshot `/tmp/bsc-review/report-wording-r3/`
- The only change from the accepted round 2 tree: the two notes files `plans/report-wording_codex.md` and `plans/report-wording_fable.md` are dropped from the change, because they fail the markdownlint commit hook and are not needed (the decisions live in the owner's doc). No code or test changed.
- Verification: `make check` 1976 passed on round 2's tree; this round removes only those two Markdown files.

## Verdict, report-plain-wording-1, round 3

- The snapshot hashes to the recorded round 3 tree. The staged diff applies in reverse, and both notes are absent. Round 2's snapshot was removed after acceptance, so I could not compare the two trees byte for byte.
- I rechecked RPW-01 through RPW-04 and reran all 333 targeted tests against round 3, including the two-page print test. All passed. No blocking findings.
- Verdict: accepted
