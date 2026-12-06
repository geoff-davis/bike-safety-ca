# Review: county-hospital

## Loop

- Loop ID and round: `county-hospital-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-county-hospital`
- Reviewer: `bsc-reviewer` (Codex)
- Base commit: `3196984`; snapshot: `/tmp/bsc-review/county-hospital-r1/`
- Expires (UTC): `2026-12-06T03:48:49Z`

## Handoff, round 1

- Tier: Small
- Intended behavior: Geoff asked for hospital figures for Alameda County
  and San Mateo County (Berkeley, Menlo Park, Redwood City, San Mateo, and
  later Oakland) as soon as their EpiCenter tables arrived. The two counties
  in `site/cities.yaml` gain `hospital:` paths to
  `output/hospital/hospital_profile_alameda` and `..._san_mateo`, built with
  `hospital.profile --county` from tables pulled by #122/#123, in the same
  form as Santa Clara and San Francisco.
- Changed: `site/cities.yaml` only.
- Verification:
  - `make check` | worktree | passed | slow deselected | bsc-implementer
  - Real-data site build from this tree: 31 pages (29 before), build checks
    pass; `county/alameda/` and `county/san-mateo/` have the report page and
    `report.pdf`; Berkeley links Alameda County, Redwood City links San Mateo
    County, and the home page lists all four county reports. Page audit of
    home, both county pages, Berkeley and Redwood City at 390 and 1280 px: no
    problems. The reports credit CDPH/EpiCenter on every table.
- Known limitation, out of scope: in the profile's first chart a long range
  label ("296.9 to 308.3") can run into the second chart; it comes from the
  existing chart code and will be a separate issue.

## Review, round 1 of 3

Loop `county-hospital-1`. **Round 1 verdict — Accepted.**

No findings. The two staged report stems follow the catalog's naming convention. All 78 tests in `tests/test_site.py` passed. A ten-city synthetic build verified that Berkeley links to Alameda County and that Menlo Park, Redwood City and San Mateo link to San Mateo County. All four city pages also link to the statewide figures. The home page links to all four county reports, and each county page links to its corresponding PDF. The implementer's build verified the real report artifacts.
