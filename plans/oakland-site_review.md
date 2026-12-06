# Review: oakland-site

## Loop

- Loop ID and round: `oakland-site-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-oakland-site`
- Reviewer: `bsc-reviewer` (Codex)
- Base commit: `031c33e`; snapshot: `/tmp/bsc-review/oakland-site-r1/`
- Expires (UTC): `2026-12-06T17:36:13Z`

## Handoff, round 1

- Tier: Small (configuration only)
- Intended behavior: Geoff asked to add Oakland, parked until walkbike's
  Oakland school study was ready (walkbike-implementer confirmed
  `oakland_schools_2026-12-06` is for publishing).
- Changed:
  - `config/oakland.yaml`: a `prints:` city framing at zoom 12, with a
    comment (zoom 13 cuts many crashes off the page).
  - `site/cities.yaml`: Oakland under Alameda County (already on the site),
    with its output folder and the route study, in id order.
- Outputs (not shared): Oakland's ranking (full model, fitted from main on
  the same crash-table vintage as the other cities); its report, map and
  PDFs rebuilt with main after #127, so its corners use the shared conflicts.
- Verification:
  - `make check` | worktree | passed | slow deselected | bsc-implementer
  - Real-data site build from this tree: 48 pages, build checks pass; the
    print shows nearly all of the city's crashes; page audit of home,
    Oakland's page, crash map and route map at 390 and 1280 px: no problems.

## Review, round 1 of 3

Loop `oakland-site-1`. **Round 1 verdict — Changes required.**

- **OAK-001 — Blocking, confirmed.** `docs/forecasting_model.md:64–69`. The fitted-weight paragraph identifies its sample as “the 21 cities on the site in December 2026,” and Oakland makes 22 in the same month. The month alone now leaves the scope of the range unclear. Identify the sample as the 21 cities published before Oakland was added, or verify the range with Oakland included before describing all 22.

All 228 tests in `tests/test_site.py`, `tests/test_config.py` and `tests/test_report.py` passed. A synthetic 22-city site build verified Oakland's Alameda County grouping and hospital link, crash map, model section, PDF link and school route map link using the staged relative export path. The Oakland print config generates the intended zoom 12 URL. The implementer's checks verified the real export and print coverage.

## Handoff, round 2

- OAK-001 fixed by verifying all 22. Oakland's weight towards a corner's own
  count, recovered from its ranking as before, is 0.234 (one value for every
  corner). It lies between a tenth and a third, so the range, the named
  extremes (Hayward 0.018, Santa Clara 0.049, San Francisco 0.505) and "most"
  (now 16 of 22) still hold; the sentence now says 22 cities.

## Review, round 2 of 3

Loop `oakland-site-1`. **Round 2 verdict — Accepted.**

- **OAK-001 — Resolved.** The fitted-weight paragraph now describes 22 cities, matching the staged December 2026 catalog. The implementer's measured Oakland weight of 0.234 falls within the existing range and brings the share between a tenth and a third to 16 of 22. The existing examples still describe the reported low and high weights.

The Oakland config and catalog blobs match round 1, whose synthetic build verified the published links. All 228 targeted config, report and site tests passed again. No new findings.
