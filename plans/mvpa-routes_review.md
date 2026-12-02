# Review: mvpa-routes

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `4085c41`; snapshot: `/tmp/bsc-review/mvpa-routes-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `mvpa-routes-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `../bike-safety-ca-mvpa-routes`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-02T06:17:12Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria: walkbike exported two school
  studies for the site; Geoff asked to add them. `site/cities.yaml` gives
  Mountain View `routes: [../walkbike-routes-reports/mountain_view_schools_2026-12-01b/schools/site]`
  and Palo Alto the same for `palo_alto_schools_2026-12-01b`, like Los
  Altos's entries. Each city page then shows a study card with its map,
  walking and cycling priorities listed separately.
- Changed areas: `site/cities.yaml` only (4 lines). The exports live outside
  this repository and are not in the snapshot.
- Verification: `make check` | 4085c41 + this change | exit 0, 763 passed | slow
  tests deselected | implementer. Site built locally: both exports are
  site.json version 1, draft, study city matching the page; each page shows
  "Walking priorities (5)" and "Cycling priorities (5)" (Mountain View's list
  is 203 cycling and 22 walking, so the separate lists matter); map previews
  made; no "priority needs".
- Settled decisions (do not re-report): walking and cycling separate (#50);
  layout (#53). The studies' caveats (draft entrances, approximate traced
  areas, unverified middle-school split) are in their own credits.
- Known limitations and out of scope: none.

## Review — mvpa-routes-1, round 1

Verdict: **accepted, round 1**. No findings in the config change.

Parsed the snapshot YAML and verified each city appears once with its exact corresponding school-export path: Mountain View and Palo Alto both use the requested `2026-12-01b/schools/site` layout. Paths retain the existing relative-to-`--root` convention. Reviewed the unchanged consumers: route loading, per-mode priorities, study cards, thumbnail selection and full study-source disclosures are already supported. This diff changes no code or grouping/layout rules; no additional runtime tests were needed for the four-line config addition.

The exports are outside the snapshot and were not accessed. Their existence, city/version/draft metadata, priority counts, caveat/source content, rendered previews, absence of old wording and the reported 763-test/real-build results remain implementer-supplied evidence, not independently verified findings. No protected paths, records or real maps were opened.

Ledger: no findings; mvpa-routes-1 accepted at round 1. Implementer releases the reviewer lock. Acceptance does not authorize commit, push, merge, publication or deployment.
