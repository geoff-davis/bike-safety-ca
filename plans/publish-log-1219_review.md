# Review: publish-log-1219

## Loop

- Loop ID and round: `publish-log-1219-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-publish-log`
- Reviewer: `bsc-reviewer` (Codex)
- Expires (UTC): `2026-12-19T06:35:52Z`

## Handoff, round 1

- Tree: `ec50e8f0c1d5ab25b86e7c85d7781b8cfbbc11c1`
- Snapshot: `/tmp/bsc-review/publish-log-1219-r1/`
- Tier: Small
- What it does: records Geoff's publish of `main` `ff51d0d` (deployment `9e181e24`) in `plans/site.md`. Adds the 44 corner addresses that build has and `site/published-corners.txt` lacked, under a dated comment, so those pages are kept if their corners later leave a list. That's the rule written at the top of that file.
- How the addresses were found: every `<city>/corner/<streets>/index.html` in the published build (240), minus the 196 already listed, gives 44. Nothing is removed.
- Verification: `make check` on the staged tree passes, 2244 tests. That includes the site tests that load the list.
- Requested: check that the list still parses for `build.load` (comments, no duplicates, one address a line), and that the log entry is accurate to the diff. Record a verdict naming `publish-log-1219-1`, round 1, with this Tree.

## Verdict, publish-log-1219-1, round 1

- Tree: ec50e8f0c1d5ab25b86e7c85d7781b8cfbbc11c1
- Verified the tree excluding the handoff and reverse-checked the diff. The original list matches the base blob byte for byte. The dated addition contains 44 new addresses, one per line. All 240 are distinct and cover the 22 configured cities.
- The parser and build.load returned the exact address set with output directory existence mocked. All five focused publication tests passed. The rollback ID matches the previous log entry, and the Oakland example is in the original list. The log agrees with the diff and handoff. The deployment, total built page count and live HTTP checks were outside the snapshot.
- Verdict: accepted
