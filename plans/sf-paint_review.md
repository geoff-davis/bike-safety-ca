# Review: sf-paint

## Current state

- Status: complete (accepted in round 2)
- Base commit: `e659eaf` (main after #436); snapshot: `/tmp/bsc-review/sf-paint-r2/`

## Loop

- Loop ID and round: `sf-paint-1`, round 2 of at most 3
- Implementer: `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-sf-paint`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Expires (UTC): `2026-12-18T19:46Z`

## Handoff, round 1

- Tree: `a4f05377790cdeaf68815bd722e1ec370ca1bdf7`
- Intended behavior: `config/streets/sf_quick_builds.yaml` marks the three projects that
  the method page counts as "paint or markings only" as `note_only: paint_only`:
  Brannan Street (Embarcadero to Division), California Street (Arguello to 18th) and
  Mission Street (Trumbull to Geneva) / Geneva Avenue (Mission to Prague). That is every
  change entry with those labels, 43 entries, plus a header comment. The tag is the same
  one the Oakland list uses (`config/streets/oakland_changes.yaml`, issue 414). A
  tagged change gives a dated note and never takes the corner off the list
  (`checks/rough_change.py`, `note_only`). This is needed before the watch rule is
  applied to San Francisco on the site.
- Check: every tagged entry carries one of the three labels, no other entry is tagged,
  and the YAML stays valid.
- Verification: `make check` | 2210 passed | bsc-implementer-3. `rough_change` on SF
  with this file: the California at Arguello stand-out is now noted/paint_only, and the
  rest are unchanged (14 cleared, 8 back on the list).

## Verdict, sf-paint-1, round 1

- Tree: a4f05377790cdeaf68815bd722e1ec370ca1bdf7
- Verified the snapshot hash and reverse-checked the diff. The YAML parses. Of 186 change entries, exactly the requested 43 carry paint_only (11 Brannan, 19 California, 13 Mission/Geneva). The only other edit is the header comment.
- Grouping by listed coordinates, I checked watch at 1, 48 and 96 months. All 40 paint-only locations stayed noted. Brannan at 3rd, 5th and 7th also has later physical work. Each decision matched the physical work alone. I did not rerun the city data. No findings.
- Verdict: accepted

## Handoff, round 2

- Tree: `4637594700ea00849396bbcbf27552294fb64d9b`
- What changed since round 1: main (with #436, the new `docs/changed_corners.md`) is
  merged in, and that page now gives San Francisco's figures with the paint projects
  tagged: 10 back on the list (8 in San Francisco), one sentence that SF's report
  applied neither rule before, and the three paint-only projects named. Those doc lines
  were accepted in loop `changed-corners-doc-3`, round 2; the YAML is unchanged from
  round 1.
- Check: the combined tree is round 1's YAML plus main plus those doc lines, nothing else.
- Verification: commit hooks (markdownlint, `make test` without the slow tests) passed
  on the commit | bsc-implementer-3.

## Verdict, sf-paint-1, round 2

- Reviewed snapshot tree including the updated handoff: 5139d2572ce2a0f884430fa6140a2b832e5bc115. I could not independently reproduce the recorded 4637594700ea00849396bbcbf27552294fb64d9b. Confirm that only the exempt handoff differs before relying on that ID.
- The diff against e659eaf reverse-checks and contains only the accepted YAML (1346ec6) and documentation (0e9dbde). The YAML parses with all 43 intended tags across the three projects and no others. No content findings. Acceptance covers the reviewed snapshot with the handoff excluded from comparison.
- Verdict: accepted
