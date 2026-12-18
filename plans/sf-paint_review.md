# Review: sf-paint

## Current state

- Status: complete (accepted in round 1)
- Base commit: `9f99299`; snapshot: `/tmp/bsc-review/sf-paint-r1/`

## Loop

- Loop ID and round: `sf-paint-1`, round 1 of at most 3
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
