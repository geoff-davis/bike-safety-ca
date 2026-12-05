# Review: export-names

## Current state

- Status: complete (accepted in round 1)
- Next action: commit, push, pull request
- Base commit: `491c449`; snapshot: `/tmp/bsc-review/export-names-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `export-names-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-city-d9`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-05T20:32:04Z` (sent `2026-12-05T19:32:04Z`)

## Handoff, round 1

- Tier: Small
- Intended behavior: `site/cities.yaml` points the seven route studies at
  walkbike-routes' page rebuilds of 2026-12-05 (walkbike-routes #107: maps say
  "the crash model", no repository or module names in reader text). Only the
  seven folder names change; no routing changed.
- Verification: real site build from this branch (114 pages, exit 0); a scan
  of every page with link addresses removed finds no "walkbike_routes.",
  ">walkbike-routes<" or "walkbike-routes project"; "bike-safety-ca" remains
  only as visible github.com addresses and in the hospital pages'
  `links.MADE_WITH` footer (out of scope, needs a PDF reprint). In the
  exports themselves "bike-safety-ca" is only in GitHub URLs.
  `make check` passes (run at commit).
- Note for the reviewer: the export folders are outside the repository and
  are not in the snapshot; review the diff only.
- Settled decisions: publish the six current cities on these exports (Geoff).

## Review, round 1 of 3

Loop `export-names-1`. **Round 1 verdict — Accepted.**

No findings. A check of the staged diff confirmed that all seven route paths retain the same study names, order and `/site` suffix. Each now points to its `2026-12-05` directory. The review covered the staged diff. The implementer's 114-page build and text scan supply the verification of the external exports.
