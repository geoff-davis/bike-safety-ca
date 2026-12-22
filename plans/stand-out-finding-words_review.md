# Review: stand-out-finding-words

## Loop

- Loop ID and round: `stand-out-finding-words-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634HkthVFQbiXhcn8646`
- Reviewer: `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-22T16:31:09Z`

## Handoff, round 1

- Base commit: `940c66beab6ace8a37c83aad78e9c2334292fdba`
- Tree: `d540b8f6ad8a7304eb492ed9ae8fe9c0ebe3a3f5`
- Snapshot: `/tmp/bsc-review/stand-out-finding-words-r1/`
- Tier: Small
- What it does: Geoff asked for a better phrasing of the sentence above a city page's stand-out table ("Of the 9 on this list, 7 have more than 2 bike crashes on record. The other 2 have only 2, too few to be sure."). It now reads "The evidence is stronger at 7 of these 9 intersections. The other 2 have had only 2 bike crashes each, too few to be sure they stand out." Words only: the counts, the `weak` column and every other place that says "too few to be sure" are unchanged.
- Changed: `listed_finding` in `src/bike_safety_ca/site/build.py` (its one caller is the city page) and its tests in `tests/test_city_fold.py`.
- Conditions: no corners; one corner, weak or not; two corners, none weak ("Both"); all weak; none weak; mixed with one strong; mixed with one weak. Each but two weak corners has a whole-sentence test.
- Verification: `make check` passes on this tree, 2355 tests.
- Settled: the wording itself, "intersections" (the page's word), and "at least 3" for a corner that is not weak.
- Requested: grammar and number in every case, and that no page or document still describes the old sentence. Record a verdict naming `stand-out-finding-words-1`, round 1, on a line starting `- Verdict:`.

## Verdict, stand-out-finding-words-1, round 1

- Tree: d540b8f6ad8a7304eb492ed9ae8fe9c0ebe3a3f5
- No blocking findings. The minimum listed count and the weak cutoff are both 2, so “only 2” and “at least 3” match the rules. All 10 finding tests passed. I also checked the rendered sentences for two weak intersections, one weak out of two, and two weak out of nine. Counts, verbs and pronouns agree throughout.
- I found no stale description of the old sentence in the page sources or documentation.
- Verdict: accepted
