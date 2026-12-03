# Review: routes-dec2

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `51d8205`; snapshot: `/tmp/bsc-review/routes-dec2-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `routes-dec2-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `../bike-safety-ca-routes-dec2`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-03T04:11:22Z`

## Handoff, round 1

- Tier: Small
- Intended behavior: `site/cities.yaml` points Mountain View and Palo Alto
  at walkbike-routes' 2026-12-02 school exports, which list each school's
  own map (`files.destinations`) and carry the site-bar slot (format as in
  #58). The new folders are `<run>/site` directly, not `<run>/schools/site`.
- Verification: `make check` | 51d8205 + this change | exit 0 | implementer.
  Site rebuilt locally: Mountain View lists 12 school maps, Palo Alto 17,
  each with the breadcrumb bar.
- Settled decisions: as in #58.

## Reviewer verdict, round 1

- Verdict: **accepted, round 1**.
- Findings: none. Both changed route paths match the stated 2026-12-02 exports and direct `<run>/site` layout; the loader resolves them relative to `--root` as intended.
- Validation: parsed the snapshot's YAML and checked both exact route values. Review confined to the staged diff and named snapshot; external exports and generated site were not inspected, so the school counts and rebuilt-site verification remain the implementer's reported checks.
- Acceptance does not authorize a commit, push or merge.
