# Review: hospital-wording

- Status: ready for reviewer
- Loop ID and round: `hospital-wording-1`, round 2 of at most 3; expires (UTC) 2026-12-31T16:11:11Z
- Base commit: `8194b38`; snapshot: `/tmp/bsc-review/hospital-wording-r2/`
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
