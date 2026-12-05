# Review record: unusual-writeup

- Loop ID and round: `unusual-writeup-1`, round 1 of at most 3
- Implementer: `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-unusual-writeup`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Base commit: `aa0a0d9` (main)
- Expires (UTC): `2026-12-05T00:19:21Z`
- Status: accepted in round 2
- Next action: commit when the user says so

## Handoff, round 1

- Snapshot: `/tmp/bsc-review/unusual-writeup-r1/`.
- Tier: Standard
- Intended behavior:
  1. `checks/candidates._revision` runs git in the code's own folder, so a run record names the commit of the code that ran, not of the folder the command was started from. Found in the held-out run: started from the main checkout with `uv run --project <worktree>`, run.json named the main checkout's HEAD. This affects every check that uses it (candidates, evaluation, and unusual_final once #107 merges).
  2. The plan of #107 (`plans/unusual-validation.md`, sections 5 and 6) was run once on the 42 final-test cities. Its section 6 "A passes, B1 or C1 fails" route: the methods page (`site/methods/risky-intersections.md`, "How it was tested") replaces the development-city table with the held-out result and keeps the old as an earlier test, with sentences for B and C; section 5.6 of `docs/forecasting_model.md` gains a held-out subsection with every table, D and the criteria.
- Results (aggregate figures only, no record data): A1 pass 3.10 (2.48–3.76); A2 pass 0.98 (0.78–1.18); A3 unscorable (4 eligible cities, all above); B1 pass 0.216 (0.108–0.331); C1 fail 1.78 (0.53–3.18). The plan counts unscorable as not passed; the user decided to read A as passed on A1 and A2 and to report it as the rules say. Both pages state the rule, that A did not formally pass, and that the reading was decided after the result.
- Please check: the fix and its test; that the two pages describe the plan's criteria and rules accurately (you reviewed the plan), and that nothing claims more than the figures. Figures are taken from the run's result.json and cities.csv, which you may not see; check their internal consistency (e.g. 28 of 68 vs 13.3 gives 0.216; 84/27 = 3.1).
- Verification: `make check`: lint, mypy clean, 892 passed. The new test fails without the fix (it returns "unknown" from a folder outside the repository) and passes with it.
- Condition inventory:

  | Condition | Test | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | started from a folder outside the repository | `test_the_run_record_names_the_running_code_not_the_folder` | caught | skips when not in a git checkout |

- Settled decisions: A read as passed, reported with the rule (the user's decision). The held-out run's run.json keeps its wrong revision; a note beside it in the output folder names 3f0ddf2.

## Review, round 1 of 3

Loop `unusual-writeup-1`. **Verdict for round 1: Changes required.**

- **UW-01 — Blocking, confirmed.** `site/methods/risky-intersections.md:116` and `:130`. “Held back from all the work on the model” obscures the prior use of these city-years. The accepted plan and the technical write-up's section 2.6 document that the sample had already been scored for corner-level ranking capture and again for an added regression. Also, A3 eligibility depends on at least two later crashes *expected from the background at listed corners*. Saying only four cities “had enough crashes” suggests an eligibility gate on recorded crashes. State the prior use and the expected-count gate. Both drafts already distinguish the formal A outcome from the post-result interpretation.
- **UW-02 — Blocking, confirmed.** `site/methods/risky-intersections.md:125`. The 41% is 28 of 68 *usable later crashes* at listed corners with a usable early crash. The public sentence applies the eligibility qualification to the early crashes alone, so it reads as 41% of all later crashes at those corners. The 20% comparison shuffles later pattern labels among usable later crashes within each city and keeps the counts at the corners. State that denominator and comparison, as the technical account does.
- **UW-03 — Blocking, confirmed.** `site/methods/risky-intersections.md:128` and `docs/forecasting_model.md:928–932`. The 43 recorded against 90 estimated is a pooled result for the band with estimate-to-background ratios above four. Both pages turn it into a claim about the estimate at a single corner. The band supports saying that its corners collectively recorded about half the model's estimate. These totals do not establish that any particular corner is overestimated or that overestimation is likely at an individual corner.
- **UW-04 — Blocking, confirmed.** `docs/forecasting_model.md:871–875` and `:907–915`. The accepted plan reports the same A descriptive ratios for the one-crash and other groups. The technical write-up gives the one-crash ratios and intervals but only the other group's raw sums. Its pooled intervals cannot be recovered from that table. Report them from the existing run. For D, identify the reported center and interval as the median and 5th–95th percentiles of the draws, and identify the background draws as the prior gamma followed by Poisson.

The printed totals, pattern differences and rounded ratios are internally consistent with the handoff. All 19 staged candidates tests passed, including the revision regression test with a synthetic Git worktree. An independent launch from a different checkout selected the running code's worktree commit. Verification used the staged aggregate text only. No held-out record or run output was opened.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/unusual-writeup-r2/`.
- UW-01: the methods page says the 42 were held back for the final test, not used to build the model or rule, and that their later years had been used to score the ranking (pointing to section 2.6); 5.6 says the same. The A3 sentence now states the gate: cities whose listed corners' background gave at least two later crashes.
- UW-02: the methods page defines a crash's kind, says the 41% is 28 of 68 later crashes that could be read at listed corners with a readable early crash, and describes the shuffle (later kinds among the city's corners, each corner's count kept).
- UW-03: both pages now say the corners above four times background together recorded about half the estimate, and 5.6 adds that pooled totals do not show how far any one corner's estimate is off. The single-corner claim is gone.
- UW-04: 5.6 gives the other group's ratios and intervals (1.28, 1.16–1.40; 1.03, 0.94–1.13, from result.json's reported figures); D's figures are named as median and 5th–95th percentiles, and the background draws as prior gamma then Poisson.

## Review, round 2 of 3

Loop `unusual-writeup-1`. **Verdict for round 2: Accepted.**

UW-01 through UW-04 are resolved. Both accounts disclose the earlier use of the city-years and distinguish the formal A result from its interpretation after the run. The methods page describes A3's expected-count gate and the eligible later-crash denominator for B. The estimate-to-background result stays at the pooled band level. The technical account includes the other group's ratios and intervals and identifies the predictive medians, percentiles and background draws.

The two accounts agree on group counts, and the printed totals and ratios are internally consistent. All 19 staged candidates tests passed in the synthetic worktree harness. An independent launch from a different checkout still identified the running code's worktree commit. Verification used the staged aggregate text only. No held-out records or run outputs were opened.
