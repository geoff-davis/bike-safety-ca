# Review: home-layout

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `1e44d39`; snapshot: `/tmp/bsc-review/home-layout-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `home-layout-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-home-layout`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-13T05:40Z`

## Handoff, round 1

- Tree: `05f9a0c477b15cf1ddaa06710d114d7533f99dfb`
- Tier: Small
- Intended behavior and acceptance criteria (follow-ups from #315):
  - Home page at a desktop width (960 px and up): the opening (title, lead, guide line,
    search) is the left column and the figures with their coverage note stand in a
    right column of 19rem behind a green left rule, rather than under the opening with
    the right half of the page empty. Two small figures side by side, the crash total
    on its own line. Under 960 px nothing changes: everything stacks as before.
  - `build.py` home: the hero's opening is wrapped in `div.opening > div.intro` and
    the figures and `p.coverage` in `div.at-a-glance`. The class name avoids the
    existing `.glance` rule (a city page's box).
  - A draft study label (`.draft`) and the reporting-change note under a city's crash
    map (`div.reporting`) share one caution look: the draft label takes `.warn`'s
    background, ink and edge colors with a 1px border; the reporting note's left rule
    and its triangle turn the same amber (#e3c766 / #8a6a00) instead of grey.
- Changed areas: `src/bike_safety_ca/site/build.py` (home only),
  `src/bike_safety_ca/site/style.css`, `tests/test_site.py` (two new tests).
- Verification: `make check` on this diff over the same content as base (1875 passed);
  screenshots at 1400, 960 and 390 px of the home page, plus the Sunnyvale study's
  draft label and Alameda's reporting note, all looked as intended (in a scratch build,
  deleted).
- Settled decisions (do not re-report): the look is a design choice; download links
  already share one treatment ("PDF, size" in muted text), left as they are.
- Known limitations: the `.warn` box itself is only used by route pages now.

## Verdict, home-layout-1, round 1

- No blocking findings. All 137 site tests passed. The draft label and reporting note use the intended caution colors.
- In Chromium the synthetic homepage stacked the figures below the introduction at 320, 390 and 959 px. At 960 and 1400 px the figures occupied a 304 px right column with the crash total below the city and county counts. Tasks stayed below both blocks and no tested width had horizontal page overflow.
- Verdict: accepted
