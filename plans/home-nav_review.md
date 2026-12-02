# Review: home-nav

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `891f05e`; snapshot: `/tmp/bsc-review/home-nav-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `home-nav-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `../bike-safety-ca-home-nav`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-02T22:36:08Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior (all asked for by Geoff, iterated with him on the local site):
  - Site navigation on every page, the report pages included (`_links`:
    Cities, Statewide injuries, Credits, Code); left off printouts, as are
    the city page's section buttons.
  - Front page: "Cities and counties"; under each county (indented) a
    "Bike injuries treated in hospital" link when it has a report, then its
    cities; each city's badges link to that part of its page (crash map →
    #crashes, risky intersections → #model when it has a ranking, walking
    and cycling routes → #routes when it has routes); a California entry
    (`#hospital`) links the statewide page; an About section links both
    GitHub repositories (both public).
  - City page: hospital section first ("Bike injuries treated in hospital",
    "police counts below"), then Crash map, Risky intersections (was
    "Model-ranked intersections"; "Ranked by the crash model's estimate of
    bike crashes at each corner"), routes; buttons in that order.
  - "Predicted risk" becomes "risky intersections" everywhere a reader sees
    it: PDF labels, the crash map's view switch, panel and print titles
    (`movement_map.html`), the top-corners list title (`ranking.py`), the
    guide. Statewide page titled "Bike injuries treated in hospital,
    California" (`_injuries`), like the county reports.
  - Config: San Francisco's county named "San Francisco County"; Los Altos
    gets a `city` framing (centre, zoom 13), so its preview and city.pdf
    frame the city.
- Verification: `make check` | 891f05e + this change | exit 0, 763 passed |
  slow tests deselected | implementer. The four city maps and the site were
  rebuilt locally; no "predicted risk" left in any map; screenshots checked.
- Settled decisions (do not re-report): "crash", not "accident" (Geoff
  agreed to keep it); badge and section wording as chosen with Geoff.
- Known limitations: the internal names (`predicted_risk.pdf`,
  `?view=risk`, `#model`) are unchanged on purpose, so links keep working.

## Reviewer verdict, round 1

- Verdict: **accepted, round 1**.
- Findings: none. No correctness bugs or regressions found in the staged diff and snapshot for the stated scope.
- Validation: reviewed navigation paths, section targets and ordering, report-page insertion, print visibility, PDF labels and the Los Altos framing configuration. Ran the snapshot's `tests/test_site.py` and `tests/test_report_ranking.py` against its own `src` with bytecode and pytest cache writes disabled: **23 passed**.
- Review was confined to `/tmp/bsc-review/home-nav-r1/` and this handoff; no real-record data or generated outputs inspected. This verdict does not authorize a commit, push or merge.
