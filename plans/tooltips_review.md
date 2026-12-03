# Review: tooltips

## Current state

- Status: complete (accepted, round 1)
- Next action: none (moved onto main at `129fd8c` with no conflict; the change itself is unaltered)
- Base commit: `611a4f6`; snapshot: `/tmp/bsc-review/tooltips-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `tooltips-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-tooltips`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-03T20:56:18Z` (sent `2026-12-03T19:56:18Z`)

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria: the user asked for tooltips
  over the maps and buttons that say a little about what they are, and
  approved the wording. Each of these now has a `title` with one sentence:
  - the home page's city links (crash map, risky intersections, walking
    and cycling routes), in both the few-cities and many-cities forms;
  - the home page's small map pictures (on the link around the picture);
  - the four buttons at the top of a city's page.
- The change:
  - `src/bike_safety_ca/site/build.py`: `_hint(section, city)` returns the
    escaped sentence. The crash map's names the city and, when the city
    has a summary, its years (`glance(city).years`).
  - In the many-cities form the link is a picture alone, and its `title`
    was its name; it is now the name, a colon and the sentence. Its
    `aria-label` is still the name alone.
  - The city page's buttons are built in one loop (the risky
    intersections button still only when the city has a ranking).
  - `tests/test_site.py`: the tests that quote these links now expect the
    `title`. The wording is pinned once for each kind on the home page;
    elsewhere a pattern accepts any `title`.
  - `docs/guide.md`: one paragraph.
- Changed areas and affected consumers: the home page and each city page.
- Verification (run by bsc-implementer): `make check` passed (count in
  the commit message); the real site was built and its tooltips listed
  (the four cities' crash sentences carry 2015–2026).
- Settled decisions (do not re-report): the wording (approved by the
  user); a `title` is not shown on a touch screen, which is accepted
  because it only adds to the link's visible or spoken name; the home
  page's hospital links get none, because the words after them already
  say what they are.
- Known limitations and out of scope: none known.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Reviewer verdict, round 1

- Verdict: **accepted, round 1**.
- Findings: none. The shared hint helper escapes city names and supplies summary years only when known; titles are applied to both home-list forms, thumbnail links and city jump buttons. The button loop preserves ordering and the conditional model button, and icon-only links retain their accessible names.
- Validation: snapshot `tests/test_site.py`: **33 passed**. An independent synthetic probe confirmed a city name containing quotes and an ampersand remains one valid title attribute, and a missing summary omits dates.
- Review confined to `/tmp/bsc-review/tooltips-r1/` and this handoff; no real records or generated site outputs inspected. Wording and the accepted native-title limitations were not reconsidered.
- Acceptance does not authorize a commit, push, merge or deployment.
