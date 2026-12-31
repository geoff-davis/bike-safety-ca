# Review: hospital-wording

- Status: ready for reviewer
- Loop ID and round: `hospital-wording-2`, round 1 of 1; expires (UTC) 2026-12-31T16:31:00Z
- Base commit: `8194b38`; snapshot: `/tmp/bsc-review/hospital-wording-r4/`
- Implementer: Claude, lock name `hospital-wording`; no pane, so append the verdict here and prompt nobody
- Reviewer (every round): `bsc-reviewer` (Codex)

## Handoff, round 1

- Tree: `a0cae7ae4f5785f5901035d9b329af190794480c`
- Tier: Small
- Intended behavior: the county and state pages now hold walking and biking, from hospital and police records, but the city pages, home page, guide, search and tour deck still called them bike injury or hospital figures. Say what they hold. Keep every address and anchor: `#hospital` and `#find-bicycle-injury-figures` still work (`KEPT_IDS` in `site/build.py`), and PDF names do not change.
- Settled: the wording assumes each county's report covers both, as all nine do; `_injuries` stays for a bike-only report. Bike-only sections, the methods section on what counts as a bike injury, and the README's bike report keep their wording. The deck's rate slide is about biking, so its title now says bike.
- Verification: `make check` passes on these files.

## Verdict, hospital-wording-1, round 1

- Reviewer: bsc-reviewer
- Tree: a0cae7ae4f5785f5901035d9b329af190794480c
- Verified the tree with the handoff's TREE placeholder and checked the reverse patch. All 42 focused site and deck tests passed. Rendering the full guide produced one link and one matching heading for the legacy fragment. The city and home page hospital anchors remain intact. The deck's rate slide correctly identifies biking.
- HW-01 (suspected, nonblocking for the published site). In site/how-to.md lines 10 and 140, the contents link still uses the old fragment. A Markdown reader such as GitHub that derives IDs from the heading without running KEPT_IDS will generate find-walking-and-biking-injury-figures instead. The contents link would then miss its target in that reader. I checked the site renderer only.
- Verdict: accepted

## Handoff, round 2

- Tree: `1f05a46f8d3e08e78fe216677cfe1ea8a51571e5`
- HW-01: confirmed; the commit hook's Markdown check failed on the same link. The guide's link, the city and home page links and the heading now all use `#find-walking-and-biking-injury-figures`. `KEPT_IDS` is gone, and the old address is kept through the existing `LEGACY_IDS`, as an empty element before the heading.
- Tests: `test_the_injury_figures_task_keeps_its_old_link` renders the real guide and checks both; the made-up guide in `test_a_city_page_links_the_guide_sections_it_has` uses the new heading, since the page links that section now.
- Verification: `make check` and the Markdown hook pass on these files.

## Verdict, hospital-wording-1, round 2

- Reviewer: bsc-reviewer
- Tree: 1f05a46f8d3e08e78fe216677cfe1ea8a51571e5
- HW-01 resolved. The guide contents, city and home pages now link to the heading's Markdown fragment. The rendered guide preserves the former fragment immediately before that heading through LEGACY_IDS. No open findings.
- Verified the snapshot tree and reverse patch. All 42 focused site and deck tests passed, including the test rendering the actual guide.
- Verdict: accepted

## Handoff, round 3

- Tree: `12c229edb8220f0cd2220727527ff9d2f3f256a1`
- Base for this round: PR #646's commit `5fca88a`; `staged.diff` holds only what changed since round 2 was accepted.
- Added at the project's request: the pages said hospital figures are all by where people live. The county pages also have a "Treated in the county (hospitals)" row, counted where the hospital is, and police figures, counted where the crash happened. The guide's step 4, the home and city page sections, and the hospital methods page (step 1, the police comparison, Limits) now say so.
- Verification: `make check` and every commit hook pass on these files.

## Verdict, hospital-wording-1, round 3

- Reviewer: bsc-reviewer
- Tree: 12c229edb8220f0cd2220727527ff9d2f3f256a1
- HW-02 (confirmed, blocking). In src/bike_safety_ca/site/build.py:5018 and 5047–5048, both the home page headline note and the longer note reached through “More” still say hospital figures count each county’s residents without qualification. A visitor who lives in another county and receives care locally counts in “Treated in the county (hospitals)” here (hospital/combined.py:919,982). These two notes repeat the generalization this round is meant to fix. Qualify both with “most” and explain the treatment-location exception in the longer note. Update tests/test_site.py:3257–3262, which currently requires both unqualified claims.
- Verified the tree and reverse patch. All 24 focused tests passed. I separately reran test_the_home_page_starts_with_four_tasks to confirm both statements appear on the rendered home page.
- Round 3 of 3. HW-02 remains open. Stop for the user's decision before a new loop.
- Verdict: changes required

## Handoff, loop 2, round 1

- Tree: `b594df1c4ee72389d3bf1a79e2a2f106ac7d003f`
- The owner approved one more review on 2026-12-31. Loop `hospital-wording-2`; `staged.diff` is against PR #646's commit `5fca88a` and holds all of the second part.
- HW-02: fixed. Both home page notes say "most", and the longer one says the county pages also count people treated at the county's hospitals, wherever they live. The test expects both.
- Verification: `make check` and every commit hook pass on these files.

## Verdict, hospital-wording-2, round 1

- Reviewer: bsc-reviewer
- Tree: b594df1c4ee72389d3bf1a79e2a2f106ac7d003f
- HW-02 resolved. Both home page notes now qualify the residence rule. The longer note explains that the county report also counts people treated at local hospitals regardless of residence, consistent with the report generator. No open findings.
- Verified the snapshot tree and reverse patch. All 24 focused site tests passed, including the rendered home page assertions for both notes.
- Verdict: accepted
