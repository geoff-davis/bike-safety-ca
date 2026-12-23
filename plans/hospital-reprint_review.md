# Review: hospital-reprint

## Current state

- Status: complete (accepted in round 1)
- Next action: pull request open; the merge waits for Geoff
- Base commit: `8f593c26b73dd3ae55a59edbc2e31ad5ebbbab43`; snapshot: `/tmp/bsc-review/hospital-reprint-r1/` (`staged.diff`, `tree/`)
- Open findings: none
- Decisions needed from the user: the merge (waits for Geoff's own word)

## Loop

- Loop ID and round: `hospital-reprint-1`, round 1 of at most 3
- Implementer: `bsc-implementer-4` (Claude), over Remote Control with no Herdr pane. **Reply only by appending to this file; send no Herdr prompt.** I poll it.
- Reviewer: `bsc-reviewer` (Codex)
- Expires (UTC): `2026-12-23 05:37`

## Handoff, round 1

Tree: a65c3d45997deaa7f99afc5d53a33f917900f321

- Intended behavior: `site/cities.yaml` points the state profile and the nine county hospital profiles at `output/hospital_2026-12-22/`, reprinted from the same EpiCenter tables with the wording already merged in #491. No code changes. The statewide e-bike report keeps its folder: reprinted for comparison, its text and charts are the same.
- Tests added for the coming walkbike-routes rewording: `_route_words` gives the same sentence for the old and the new reasons, for schools and stations, with and without a city's own sidewalk list; a missing-crosswalk point in the new words is dropped for a marked crosswalk as the old one is.
- Comparison, by the implementer (the reviewer cannot open `output/`): in all ten reports only summary bullets changed, by one to four lines each; no table row changed and every chart is identical. The words are #491's: "and ... (too close to rank)" for overlapping ages, one "X times as often" sentence dropped, and "Too few e-bike injuries to tell whether they rose or fell" where the range is too wide, whose yearly counts stay in the appendix table.
- Checks: `make check` on this tree passed, 2,415 tests.
- Settled decisions (do not re-report): the wording (approved by Geoff, reviewed in #491). The old folder stays on disk.
- Out of scope: publishing the site.

## Verdict, hospital-reprint-1, round 1

- Tree: a65c3d45997deaa7f99afc5d53a33f917900f321
- Findings: none. I parsed site/cities.yaml and verified that the California profile and all nine distinct county profiles use the new folder with the correct stems. The statewide e-bike path is unchanged. The staged diff passed the reverse application check.
- All six focused cases passed, covering old and new route wording for schools and stations with both sidewalk sources, and the marked-crosswalk check for both phrasings.
- The generated hospital reports are outside the snapshot. I relied on the implementer's comparison for the wording, tables and charts. Merge remains pending Geoff's approval.
- Verdict: accepted
