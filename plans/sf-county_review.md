# Review: sf-county

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `1a171c1`; snapshot: `/tmp/bsc-review/sf-county-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `sf-county-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `../bike-safety-ca-sf-county`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-01T22:08:28Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria: Geoff asked for San Francisco's
  hospital injury page. `site/cities.yaml` gives the San Francisco county
  entry `hospital: output/hospital/hospital_profile_san_francisco`, as Santa
  Clara's has; the site then builds `county/san-francisco/index.html` from that
  profile and the San Francisco city page links to it.
- Changed areas: `site/cities.yaml` only. The profile itself is built from
  San Francisco County's EpiCenter tables (downloaded with `--profile` today)
  by the existing `hospital.profile --county "San Francisco"`; neither the
  tables nor the output are in the repository or the snapshot.
- Verification: `make check` | 1a171c1 + this change | exit 0, 762 passed |
  slow tests deselected | implementer. Site built locally with this config:
  11 pages, `county/san-francisco/index.html` present, city page links it.
- Settled decisions (do not re-report): the profile's text comes from the
  reviewed code of #49 and #51, unchanged.
- Known limitations and out of scope: PR #53 (city page layout) merges
  separately; this branch does not depend on it.

## Review — sf-county-1, round 1

Verdict: **accepted, round 1**. No findings.

Parsed the snapshot YAML and verified San Francisco's city references the updated county entry. The new hospital stem matches the existing `hospital.profile --county "San Francisco"` filename rule. Reviewed the unchanged consumers: the loader resolves hospital paths under `--root`; the build writes `county/san-francisco/index.html` and its `report.pdf` when that county has a city, and both home/city pages conditionally link to the county page. This one-setting change activates those existing paths without requiring the separate city-layout change.

The external report/table files were not accessed, so their existence, content and the implementer's reported 11-page build and 762-test result were not independently reproduced. No additional runtime tests were needed for this config-only wiring change. No protected paths, records or real maps were opened.

Ledger: no findings; sf-county-1 accepted at round 1. Implementer releases the reviewer lock. Acceptance does not authorize commit, push, merge, publication or deployment.
