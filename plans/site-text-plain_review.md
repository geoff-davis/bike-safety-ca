# Review: site-text-plain

## Current state

- Status: complete (accepted in round 2)
- Base commit: `a14895e`; snapshot: `/tmp/bsc-review/site-text-r1/`
- Decisions needed from the user: none

## Loop

- Loop ID and round: `site-text-plain-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-site-text`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-15T04:05Z`

## Handoff, round 1

- Tree: `d5cac4940ca1effc5078435a49c05f0f45b54741`
- Tier: Standard
- Intended behavior: an editing pass over the site's reader-facing text (owner's ask: clear, written for the audience of city staff, council members, Safe Routes teams and advocates, no stock LLM style), carrying the vocabulary of the report rewrite (#388) across the site: "intersection" and "similar intersections", "on the boundary with X", "difficult crossing/street", feet and miles beside metric. Removes "Takeaway:"/"Start from:" labels, bold "Not X." lead-ins, semicolon/colon chains; fixes mixed digits/words, a filter name that disagreed with the map, a guide quote of a heading the city page lacks, doubled parentheses in a hospital finding. Two headings in `site/methods/risky-intersections.md` renamed with old anchors kept via `LEGACY_IDS`.
- Changed: `site/how-to.md`, `site/methods/crashes.md`, `site/methods/risky-intersections.md`, `site/cities.yaml` (share description only), `src/bike_safety_ca/site/build.py`, `src/bike_safety_ca/report/ranking.py` (page and printed-list wording), `src/bike_safety_ca/hospital/profile.py` (one sentence); tests updated for wording only.
- Please check: no figure, claim or caveat changed in meaning (methods pages above all, including the feet/miles conversions); anchors and links still resolve (LEGACY_IDS, the crash map's links to the methods page); nothing that the crash map shares word for word was split from it.
- Verification: `make check` | tree above | 1976 passed (and the 3 slow hospital tests) | run by the implementer. A --reports build: 10 briefing PDFs, all 2 pages.
- Settled decisions (do not re-report): the vocabulary above (owner-approved); `movement_map.html` and the definitions it shares with `how-to.md` (`ranking.RISKY_DEF`, `STANDOUT_DEF`, "Stand-out corners") are left for a separate change with a browser check; `site/methods/approach.md` left as approved.

## Verdict, site-text-plain-1, round 1

- STP-01 (confirmed, blocking) in `site/how-to.md:48`. The guide now says “The first two are the cyclist's age and the years.” In Recorded crashes, the second control is Area. The map presents Cyclists, Area, Years, then More filters (`src/bike_safety_ca/report/movement_map.html:217–220`), as the methods table also shows. This introduces a wrong instruction in the section meant to match the map. Replace that sentence with “Choose the cyclist’s age group, the area and the years.” or drop the order claim.
- The staged diff matched the snapshot. All 211 tests across test_hospital_profile, test_ranking, test_report_ranking and test_site passed. I verified both renamed headings and all three legacy IDs occur once each in the rendered methods page. The shared map definitions, map links and rounded distance conversions checked out.
- Verdict: changes required

## Handoff, round 2

- Tree: `11cfaa306a17c5f0439002823e8e6c578ece48c2`; snapshot `/tmp/bsc-review/site-text-r2/`
- STP-01: `site/how-to.md` step 2 now reads "Narrow the crashes with the filters: choose the cyclist's age group, the area and the years." No other change.
- Verification: `make lint` clean; tests/test_site.py 156 passed.

## Verdict, site-text-plain-1, round 2

- STP-01 resolved. The rendered guide lists age group, area and years in the same order as the map controls. No blocking findings.
- The snapshot matches the round 2 tree. Replacing only the corrected sentence in memory reproduced the round 1 tree hash. The staged diff passed the reverse check, and all 211 tests in test_hospital_profile, test_ranking, test_report_ranking and test_site passed.
- Verdict: accepted
