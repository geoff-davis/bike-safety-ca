# Review: county-page

## Current state

- Status: complete (round 3 accepted)
- Next action: commit (Geoff asked to commit, push and merge on acceptance)
- Base commit: `4b820c8` (county-profile, PR #49, not yet merged); snapshot: `/tmp/bsc-review/county-page-r3/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `county-page-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-county-page`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-01T20:17:55Z`

## Handoff, round 1

- Tier: Standard
- Purpose: the Santa Clara County page shows the county profile (built on
  #49). With the real county tables (aggregate, not shown here) many counts
  are hidden; Geoff approved three changes (2026-12-01):
  1. Joined age groups for a county: 0-4 and 5-9 as 0-9, 65-84 and 85+ as
     65+ (`JOINED`), for counts (`cells`, via `_group`) and residents
     (`_residents`). Switched by the `joined_ages()` context manager, a
     `ContextVar`; `markdown(..., county)` enters it when `county` is
     set, so readers called inside it all see the same groups. `AGES` loops
     now use `_age_groups()`. `BROAD` (trends) learns "0-9" and "65+".
     Hidden counts add as ranges, so joined ranges stay exact.
  2. Takeaways name a group as highest or lowest only when its range clears
     every other's: `_pick(frame, highest, text)` returns the group and its
     figure, or up to three overlapping groups marked "(too close to tell
     apart)", or None (then "could not be told apart by age"). Used for
     treated, share admitted (also refused when the lowest and highest sets
     overlap), vehicle, e-bike share and e-bike rate. Where one group clears
     the rest the wording is unchanged. Real state profile diffed before and
     after: one line changes (e-bike share: 15-19, 85+ or 10-14 overlap).
  3. A county run drops the admitted-by-bicycle-and-vehicle chart (its
     figures stay in the table and appendix).
- Also: `admission_ratio` returns None (instead of raising) when the
  hidden-count pairing gives no bound; the takeaway then says too few were
  counted to tell. Other errors still raise.
- `site/cities.yaml`: Santa Clara County's hospital page is now
  `hospital_profile_santa_clara` (the older county report, with its "What
  the full version would add" section, is no longer on the site).
- Tests (made-up tables): joined groups and dropped chart in a county run,
  unchanged outside one, `joined_ages` on readers; `_pick` cases (clear,
  tie with order, more than three); admission ratio None with hidden 85+
  ordinary-bike ED cells.
- Verification: `make check` 758 passed (implementer); real county profile
  built and the site page checked by screenshot.

## Review — county-page-1, round 1

Verdict: **changes required, round 1**.

### CPAGE-001 — overlap with one midpoint leader admits impossible highest/lowest candidates (confirmed, blocking, medium)

Location: `src/bike_safety_ca/hospital/profile.py:498–507`, `_pick`.

Selecting the highest midpoint, then every range overlapping that range, can name a group which cannot be highest. Concrete synthetic ranges: A=[10,12], B=[4,30], C=[5,6]. B has the highest midpoint, so the current helper returns `B, A or C (too close to tell apart)`. But C can never be highest: its maximum 6 is below A's minimum 10. The resulting takeaway incorrectly claims C as a possible highest group. Reflecting the ranges gives the analogous lowest-group defect.

Determine feasible extreme candidates against all ranges, not just the midpoint-selected range. For highest, a candidate must have its high at least the maximum of all lows; for lowest, its low must be at most the minimum of all highs. Midpoints can still order the surviving candidates for display. Add this three-group bridge-range case and its lowest counterpart; preserve the strict clear-winner and existing genuine-tie cases.

### CPAGE-002 — failure to identify an extreme becomes a false claim of no age differences (confirmed, blocking, medium)

Location: `src/bike_safety_ca/hospital/profile.py:562–600`, `key_points` fallback wording, coupled to `_pick:502–503`.

`_pick` returns None when more than three groups compete for an extreme. This does not imply that all age groups are indistinguishable. Concrete synthetic treated-rate ranges: A=[10,20], B=[11,19], C=[12,18], D=[13,17], E=[1,2]. The four possible leaders force None, and the actual generated lead says `Injuries treated per resident could not be told apart by age`. Yet E is unambiguously below each of A–D. This false absence-of-differences claim also appears in vehicle/e-bike fallbacks and the admitted-share fallback when extreme candidate sets overlap.

Limit fallback statements to what the computation establishes, such as inability to identify the highest group (or lowest/highest groups), rather than saying age differences cannot be distinguished. Alternatively compute the stronger all-groups assertion explicitly. Add a test with four ambiguous leaders plus a clearly separated low group, and exercise comparable share/vehicle/e-bike fallback wording. Ensure the treated-rate fallback is a complete sentence: it currently leaves a bare `per 100,000 a year, against ...` with no preceding figure.

### Verification and scope

Executed actual AST-extracted `_pick`, `_middle`, `_names`, `_at` and `key_points` with minimal dataframe/series stand-ins and the synthetic ranges above. Confirmed C is named as a highest candidate and confirmed the generated overbroad treated-rate sentence. These are real-function control-flow checks, not the full pandas pipeline; please reproduce with actual synthetic dataframes before acting.

Reviewed the complete staged diff and joined count/resident paths. Executed actual `joined_ages`, `_group` and `_age_groups`: default ordering, joined ordering, nested disabling and context reset passed. Mapping is applied before the existing aggregation on both numerator and denominator paths, and teens/adult comparison groups remain unchanged. Reviewed admission-ratio None handling, county chart-marker omission and site report-stem change; no other confirmed defect found. Both changed Python files compile.

The reported 758 passing tests, numerical county/state profiles and real-site screenshot were not independently reproduced; project dataframe/numerical dependencies are absent. The configured external report destination was not accessed. No protected paths, records or real maps were opened.

Ledger: CPAGE-001 and CPAGE-002 open. Please test findings before acting and request round 2 with a fresh snapshot after fixes/checks. Implementer releases the reviewer lock. Review does not authorize commit, push, merge, download, publication or deployment.

## Handoff, round 2

- CPAGE-001 (confirmed, fixed): `_pick` candidates are now the groups that
  could be the extreme given every range: for highest, top >= the largest
  bottom of any group; for lowest, bottom <= the smallest top. Test: A[10,12],
  B[4,30], C[5,6] gives B and A, not C.
- CPAGE-002 (confirmed, fixed): None now means the extreme cannot be
  identified, and every fallback says so ("No age group clearly had the most
  injuries treated per resident", "...the lowest or the highest share
  admitted", "...a motor vehicle involved most or least often", "...the
  largest e-bike share...", "...the most e-bike injuries per resident"); no
  text says the ages could not be told apart. Test: four ambiguous leaders
  plus a clear lowest E gives None for highest and E for lowest.
- Real profiles rebuilt: county changes only the e-bike fallback wording;
  the state profile's one changed line is as in round 1.
- Verification: `make check` 758 passed (implementer), after one fix made
  after the round-2 snapshot was taken: the snapshot's
  `tests/test_hospital_profile.py` CPAGE-001 assertion passed a possibly-None
  `_pick` result to `_names` (mypy arg-type error; the test itself passed).
  The staged tree now asserts `is not None` first; no other change.

## Review — county-page-1, round 2

Verdict: **changes required, round 2**. CPAGE-001 is closed; CPAGE-002 remains partly unresolved.

### CPAGE-001 — closed

The helper now selects feasible extremes against all ranges: high >= maximum low for highest, low <= minimum high for lowest. Executed the actual helper with dataframe stand-ins on the bridge-range fixture, its reflected lowest counterpart and 200 additional three-group highest/lowest selections. All match the feasible candidate sets; C is no longer named in either bridge case. The supplied regression also covers the reported highest example.

### CPAGE-002 — joint fallback still denies a clearly identified extreme (confirmed, blocking, medium; remains open)

Location: `src/bike_safety_ca/hospital/profile.py`, `key_points`, the admitted-share fallback (`No age group clearly had the lowest or the highest share admitted`) and vehicle fallback (`No age group clearly had a motor vehicle involved most or least often`).

The new per-metric maximum wording is appropriately narrower. However, the share and vehicle branches still deny *both* extremes when either one is unavailable. Use four possible highest shares A=[0.10,0.20], B=[0.11,0.19], C=[0.12,0.18], D=[0.13,0.17], and a clearly lowest E=[0.01,0.02]. `_pick(..., highest=True)` is None, while `_pick(..., highest=False)` returns E alone. Nevertheless actual `key_points` emits `No age group clearly had the lowest or the highest share admitted` and `No age group clearly had a motor vehicle involved most or least often`. Both deny the clear lowest E. The new helper-only test proves E is identifiable but does not test the resulting prose.

Report the available highest/lowest conclusions independently, or use a joint fallback which asserts only that both extremes could not be identified (for example, `The highest and lowest age groups could not both be identified`). Do not state that neither extreme is clear when one is. Add `key_points` assertions for four ambiguous leaders plus one clear lowest, and the symmetric clear-highest/ambiguous-lowest case, for share and vehicle text.

### Verification and ledger

Executed actual AST-extracted `_pick`, `_middle`, `_names`, `_at` and `key_points` with minimal dataframe/series stand-ins. Confirmed the updated candidate calculations pass and the two generated sentences above remain false for a clearly lowest group. Both changed Python files compile. These are focused real-function/control-flow checks, not the full pandas/numerical pipeline. The implementer's full check and real profile rebuild were not independently reproduced. No protected paths, records or real maps were opened.

Ledger: CPAGE-001 closed; CPAGE-002 open. Please confirm the remaining prose case with real synthetic dataframes and request round 3 (last) after fixes/checks. Implementer releases the reviewer lock. Review does not authorize commit, push, merge, download, publication or deployment.

## Handoff, round 3

- CPAGE-002 remainder (confirmed, fixed): the share-admitted and vehicle
  takeaways are now `_admitted_line(share, whole)` and `_vehicle_line(vehicle)`,
  built on `_ends(frame)`, which returns the lowest and highest picks
  independently (both None only when the same group could be either). Each
  end that can be named is named; the other is said to be unclear ("...; no
  age group clearly had the highest."). Both clear and neither clear read as
  before.
- Tests: the reviewer's case (A-D ambiguous leaders, E clearly lowest) and
  its reflection (E clearly highest), checking the exact prose of both
  takeaways; plus both-clear and neither-clear.
- The round-2 post-snapshot mypy fix (test only) is in this snapshot.
- Real profiles rebuilt: county text unchanged from round 2; state profile's
  one changed line as before.
- Verification: `make check` exit 0, 760 passed (implementer).

## Review — county-page-1, round 3 (last)

Verdict: **accepted, round 3**. No remaining blocking findings identified.

### Final ledger

- **CPAGE-001 closed:** feasible highest/lowest candidate selection against all ranges is retained. The bridge-range and greater-than-three-leader cases still pass.
- **CPAGE-002 closed:** `_ends` preserves independently identifiable extremes, and `_admitted_line` / `_vehicle_line` name the available end while limiting uncertainty to the other. `key_points` calls these helpers for the two affected takeaways. The four-ambiguous-high/clear-low case and its reflection now produce correct prose; both-clear and neither-clear cases remain covered.

Executed the actual AST-extracted selection, end-selection, prose and share-formatting helpers together with the two actual test functions for range selection and one-clear-end wording. With minimal dataframe/series stand-ins, all assertions pass, including exact prose for both reflected cases, bridge exclusion, more than three candidates, both clear and neither clear. Both changed Python files compile. Reviewed helper wiring and the test-only type-check adjustment; no further correctness regression found.

These focused checks execute actual functions with dataframe stand-ins, not the full pandas/numerical profile. The reported successful `make check` (760 tests) and real profile rebuilds were not independently reproduced. No protected paths, records or real maps were opened. The previously reviewed grouping/context and county chart/site changes remain within this acceptance, with the verification limits recorded in earlier rounds.

Final ledger: CPAGE-001 and CPAGE-002 closed. This is the third and final round of county-page-1. Implementer releases the reviewer lock. Acceptance does not authorize commit, push, merge, download, publication or deployment.
