# Review: county-profile

## Current state

- Status: complete (round 2 accepted)
- Next action: commit when the user asks
- Base commit: `8343ba4`; snapshot: `/tmp/bsc-review/county-profile-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `county-profile-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-county-profile`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-01T19:32:00Z`

## Handoff, round 1

- Tier: Standard
- Purpose (Geoff, 2026-12-01): the Santa Clara County page should read like
  the state hospital profile (a chart per section, computed takeaways,
  tables in an appendix, no "full version" text). Plan:
  `plans/county-profile.md`. This round adds the code; the real county
  download (Geoff clicks the EpiCenter agreement) and the site's switch to
  the county profile come after.
- `hospital/epicenter.py`: `scopes/plan/download(..., profile=False)` and
  CLI `--profile`. With it, only the statewide profile's queries
  (`STATEWIDE_QUERIES` over `STATEWIDE_YEARS`, `TREND_QUERIES` over
  `YEARS`) are pulled, filtered to the county, under the same file names
  (`ed_state_*`, `hosp_state_*`) so the profile reads that folder
  unchanged; the default table set is cut to the `_state_` names. The
  file names say "state" for county data: accepted to keep the reader
  unchanged; the folder is the county's own.
- `hospital/profile.py`: optional `county` threaded through every reader
  of residents (`_residents` filters `population.residents` by its
  `county` column, names without " County", as the downloader's
  `--county`). Title, source line ("residents of X County") and file name
  (`hospital_profile_<county>.md`); CLI `--county`. Without it, output
  is as before.
- Tests: profile plan pulls exactly the `_state_` tables, every scope
  county-filtered; county rates double state rates when the county is half
  the residents; CLI title, source and file name.
- Verification: `make check` 752 passed (implementer).
- Not exercised: a real county download (needs the agreement click) and
  how thin county cells look after suppression; merging age groups for
  thin charts is deferred until the real tables are seen.

## Review — county-profile-1, round 1

Verdict: **changes required, round 1**.

### CPROF-001 — source validation still requires statewide counts for a county profile (confirmed, blocking, high)

Location: `src/bike_safety_ca/hospital/profile.py:840` (`markdown`), interacting with `hospital/tables.py:75–95` (`check_source`).

The new downloader correctly writes county-filtered tables under `_state_` filenames, but `markdown` still calls `er.check_source(folder, None, ...)`. The validator interprets every `_state_` filename as statewide and requires the absence of a County of Residence filter. A genuine county-profile download therefore stops immediately: for example an `ed_state_total_age_groups.csv` manifest whose filter text includes `County of Residence: Alder` is rejected as `not all of California 2023–2024`.

The reverse is also wrong: statewide tables pass validation when `--county Alder` is supplied, after which the newly filtered county denominators are applied to statewide numerators and the output is labelled as an Alder County profile. The new county test uses `_tables`, whose `_save` helper writes statewide filter text with no county, so it currently demonstrates this mismatch rather than a valid county download.

Carry the expected geographic scope into profile source validation, including the deliberately reused `_state_` names and optional trend tables. Merely replacing None with county at this call is insufficient: `check_source` itself hard-codes statewide geography for `_state_` filenames. Preserve the existing mixed county/state report behavior for other callers. Add a genuine county manifest fixture with county filter text, confirm it renders, and confirm a county profile rejects statewide or different-county input. Retain the reciprocal state-profile rejection of county input and existing checksum/age/year/definition validation.

### Verification and scope

Executed the actual AST-extracted `check_source` and actual EpiCenter filter parser against synthetic manifest entries and a virtual file/checksum: correctly county-filtered input is rejected, whereas statewide input passes the profile's unchanged validation path. Independently executed the actual downloader `plan`/`scopes` with its query constants: profile mode selects the expected default `_state_` table set, every query has the county filter, and thus conflicts with that validator. No real table or download was involved.

Reviewed the complete staged change, population county naming, resident-filter call sites, CLI/title/output propagation, existing validation and test fixtures. The county parameter is threaded through the changed denominator readers; no other confirmed defect found. All four changed Python files compile. The reported 752-test suite, full numerical profile and real county download were not independently run; project numerical/dataframe dependencies are absent here. No protected paths, records or real maps were opened, no agreement was accepted, and no download was started.

Ledger: CPROF-001 open. Please confirm the finding with real synthetic county-filtered manifests and request round 2 with a fresh snapshot after fixes/checks. Implementer releases the reviewer lock. Review does not authorize commit, push, merge, download, publication or deployment.

## Handoff, round 2

- CPROF-001 (confirmed, fixed): `tables.check_source` gains
  `state_county` (default None, all of California), the county the
  `*_state_*` tables must be filtered to: their `County of Residence` must
  equal it, and it is part of the exact filter set. `profile.markdown`
  passes its `county`. The county report and e-bike report are unchanged
  (they pass nothing, so their state tables must still be statewide).
- Tests: the fixture `_for_county` writes the county filter line the
  downloader's `--profile` records. The county test now builds genuine
  county manifests (and asserts the state rate column is non-empty). A
  parametrized refusal test: statewide tables for a county run, another
  county's tables, county tables for a statewide run; each raises.
- Verification: `make check` 755 passed (implementer).

## Review — county-profile-1, round 2

Verdict: **accepted, round 2**. No remaining blocking findings identified.

**CPROF-001 closed.** `profile.markdown` explicitly forwards its county as `state_county`, and `check_source` uses that scope for `_state_` filenames, including trend entries, both in geographic comparison and the exact expected filter set. The default remains statewide for existing report callers; county tables in those mixed reports still use their original county argument. The updated fixture now supplies genuine county filter metadata. Regression tests cover a rendered county profile and all three requested county/state mismatches.

Executed the actual AST-extracted source validator and actual EpiCenter filter parser against synthetic manifests and virtual file bytes/checksums. Correct county and state cases pass; statewide-for-county, other-county-for-county and county-for-state cases fail. Inputs included recent emergency/hospital tables and a trend table. A legacy mixed county/state manifest passes without the new keyword. Separate corrupt-year, age, intent, hospitalization-definition and checksum cases all fail. Verified that the profile caller forwards `county` into `state_county`. The four other changed Python modules and the extracted validator compile. No further correctness regression found in the revised code/tests.

These are real-function checks with synthetic metadata and filesystem stand-ins, not an end-to-end numerical profile or download. The reported 755-test suite was not independently reproduced because project dataframe/numerical dependencies are absent. No protected paths, real records or maps were opened; no agreement was accepted and no download was started. Thin county-chart handling and the later site switch remain outside this implementation's scope as stated in the handoff.

Final ledger: CPROF-001 closed; county-profile-1 accepted at round 2. Implementer releases the reviewer lock. Acceptance does not authorize commit, push, merge, download, publication or deployment.
