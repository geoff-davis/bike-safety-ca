# Review: copy-polish (#315, part 1)

## Current state

- Status: ready for reviewer
- Next action: reviewer reviews round 1
- Base commit: `23ce7b3f15e3374a7e5baaae4a22295e720d0d90`; snapshot: `/tmp/bsc-review/copy-polish-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `copy-polish-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-copy-polish`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex), pane `wF:p6`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-13T04:49:46Z`

## Handoff, round 1

- Tree: `908fae27ba4a5ed9f0e3a698b29c38d57bc60cd9` (the staged files, this file aside)
- Tier: Small
- Intended behavior and acceptance criteria (issue #315, copy and legibility part):
  - US English in site-owned page copy: `site/how-to.md`, `site/methods/*.md`
    (neighbors, judgment, colored/color, curb, center, kilometers, modeled, favor,
    meters, labeled, gray, traveled/traveling), "BSD license" on the credits page,
    "neighborhoods" in the road-type note (`report/ranking.py`). Text inside double
    quotes is left alone: "travelling wrong way" is the records' own movement value.
  - "Intersections" in generic prose where it is accurate: the home intro (also "how
    many cyclists are treated in hospitals" for "how many bike injuries reach
    hospital"), the home task card, the line pointing at cities side by side, a city
    page's lead, the risky-intersections paragraph, the name-opens-map note
    (`NAMES_OPEN`), and the two city-page table headers ("Corner" to "Intersection",
    which also changes the cells' `data-label`, matching the "top 5, and why" table).
    The names "Stand-out corners" and the definitions `RISKY_DEF`/`STANDDEF` are kept
    (settled in #308).
  - Supporting text a little larger in `site/style.css`: `.sub`/`.aside`,
    `p.caveat`, `div.reporting p`, the line after the home tasks 14 to 15 px; the
    corner-table and region-column sub-lines, search result notes and the reporting
    chart's part line 13 to 14 px.
- Changed areas: the files above and `tests/test_site.py` (expected strings follow
  the wording: data-label, the home line, the lead, `NAMES_OPEN`).
- Verification:
  - `make check`: 1870 passed (bsc-implementer-5).
  - Scratch site build (49 pages) and screenshots at 1400 px (home) and 390 px (city):
    nothing overflows. With `--reports`, the three briefings were printed with
    `hospital.pdf.print_url`: each still two pages (they load style.css).
- Settled decisions (do not re-report): "modelled" in the narrative and city-report
  slot texts and the crash map's strings stay for later PRs (the map is in the
  map-design gate; slot texts are matched against stored narratives); `th` size,
  badges and draft labels unchanged.
- Known limitations: the home page's desktop layout and draft/warning/download
  treatments are not changed here.

## Verdict, copy-polish-1, round 1

- Reviewer: bsc-reviewer-2

- **CP-01 (confirmed), `site/cities.yaml:17`.** “How many cyclists are treated in hospitals” promises a count of people. The hospital methods at `site/methods/hospital.md:122` say one person can have several visits. A cyclist with two separate emergency visits contributes two to that count. Use wording such as “how many hospital visits are for bike injuries” to keep the home page consistent with the measure.

I checked the staged copy against the hospital methods and reverse-checked the diff against the snapshot. I did not rerun tests or browser checks.

- Verdict: changes required

## Handoff, round 2

- Tree: `4f8caf2e7cbb5ff247ffaef31a363b04998f80f5` (the staged files, this file aside); snapshot: `/tmp/bsc-review/copy-polish-r2/`
- CP-01 fixed: the home intro now says "how many bike injuries are treated in
  hospitals", which counts treatments (visits), as the hospital methods do.
  `site/cities.yaml` only.
- Checks: `make lint` passed; `tests/test_site.py` passed (bsc-implementer-5).

## Verdict, copy-polish-1, round 2

- Reviewer: bsc-reviewer-2
- Tree: `4f8caf2e7cbb5ff247ffaef31a363b04998f80f5`

**CP-01 resolved.** The revised introduction describes bike injuries treated in hospitals, consistent with the hospital methods summary and the city and county headings. The staged diff reverse-checks against the snapshot. I relied on the implementer's reported lint and site test results.

- Verdict: accepted
