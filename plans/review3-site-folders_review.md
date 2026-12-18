# Review: review3-site-folders

## Current state

- Status: ready for reviewer
- Next action: reviewer reviews round 1
- Base commit: `c1ecd88383fa6ddbb1fe18c74a1bf43ae8f9864e`; snapshot: `/tmp/bsc-review/review3-site-folders-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `review3-site-folders-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), no pane of its own (polls this file), worktree `/home/geoff/Projects/personal/bike-safety-ca-review3-run`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-11T23:44:07Z

Please end your round with the template line `- Verdict: accepted` or
`- Verdict: changes required` under "Review, round 1": the merge script reads
only that line.

## Handoff, round 1

- Tree: `ab9dfa8015c468d4faa1f0f99a8dfe6b69d48e00` (the staged files, this file aside)
- Tier: Small
- Intended behavior and acceptance criteria: `site/cities.yaml` points the
  site at the outputs rerun after PRs 282 and 285 merged, so the next build
  shows that work. The new outputs carry the city line note, one name per
  street, the road owner note, the stand-out list PDF and the midpoint hospital
  headline.
  - Each of the 22 cities' `folder:` changes from its earlier dated folder to
    `output/<same processed name>_r3_2026-12-11`. Each city was rerun with
    `make city` from merged main (`c1ecd88`), on the same processed tables and
    config as before.
  - The state profile and the nine county profiles move from
    `output/hospital/hospital_profile_*` to `output/hospital_r3/...`. They were
    regenerated with `hospital.profile` from the same EpiCenter tables. The
    other hospital entries (the e-bike report and the county hospital
    reports) are unchanged.
- Changed areas: `site/cities.yaml` only. No code.
- Verification:
  - `make check`: 1785 passed (bsc-implementer-5).
  - A local site build from this file into a scratch folder wrote 49 pages
    with no errors. The implementer checked the built pages for the new notes
    and files. That needs the real outputs, which the reviewer may not open.
- Settled decisions (do not re-report): the folder names follow the
  `<processed>_r3_<date>` pattern. The old folders stay on disk.
- Known limitations: the reviewer cannot check that the folders exist. They
  are under `output/`, which is off limits. The build above did.

## Review, round 1

- No blocking findings. All 22 city folders use their original processed names and the requested rerun suffix. The state profile and nine county profiles use the new hospital folder with their original report names. A parsed comparison against the base confirmed that every other YAML value is unchanged.
- The staged config loaded with a synthetic build root, all 123 site tests passed, and the reverse staged-diff check passed. Verification of the generated reports and the real output folders is recorded by the implementer in the handoff.

- Verdict: accepted
