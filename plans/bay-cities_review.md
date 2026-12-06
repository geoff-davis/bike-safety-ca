# Review: bay-cities

## Loop

- Loop ID and round: `bay-cities-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-bay-cities`
- Reviewer: `bsc-reviewer` (Codex)
- Base commit: `af613f3`; snapshot: `/tmp/bsc-review/bay-cities-r1/`
- Expires (UTC): `2026-12-06T16:51:17Z`

## Handoff, round 1

- Tier: Small (configuration only)
- Intended behavior: Geoff asked to publish crash maps for the evaluation's
  held-back cities, starting with the Bay Area. Eleven are added to the site:
  Alameda, Fremont, Hayward, Pleasanton (Alameda County); Concord, Richmond
  (Contra Costa); Napa; San Rafael (Marin); Santa Clara; Fairfield (Solano);
  Santa Rosa (Sonoma). Five counties are added with hospital profiles built
  from the EpiCenter tables pulled by #122/#123.
- Changed:
  - `config/held_back/{selection,final_test}/<city>.yaml` (11): a `prints:`
    city framing, centred on the city's cyclist crashes, zoom 12 or 13, with a
    comment. The configs stay in `held_back/` so `checks.cities` and
    `checks.candidates` still skip them; `site/cities.yaml` points at them.
  - `site/cities.yaml`: five counties and eleven cities, in id order.
- Settled with Geoff: the final test is done and written up, so publishing
  these cities is accepted; a future model version needs a new held-back set.
  Rankings are fitted on every year with the plain `model` command (which
  ignores `holdout_windows`); the evaluation's windows are unchanged.
- Questions for the reviewer: does adding `prints:` to a held-back config
  change anything the evaluation or assignment code reads (assignment hashes
  the Census place code; the scoring reads `holdout_windows`)? Does any code
  assume a site city's config is directly under `config/`?
- Verification:
  - `make check` | worktree | passed | slow deselected | bsc-implementer
  - Real-data runs (not shared): 11 fits by the full model (214 to 420 bike
    crashes each); reports with PDFs; every city print shows all the city's
    crashes that match the filters; site build 47 pages, build checks pass;
    page audit of home, four city pages, two county pages and one crash map
    at 390 and 1280 px: no problems.

## Review, round 1 of 3

Loop `bay-cities-1`. **Round 1 verdict — Changes required.**

- **BAY-001 — Blocking, confirmed.** `docs/forecasting_model.md:64–67`. The explanation of the fitted weight still refers to “the ten cities on the site.” The staged catalog now contains 21 cities. Scope the quoted weight range to the original ten-city set, or verify the new fits and give the range for all 21. Changing the count alone would also change the population the quoted range claims to cover.

The eleven held-back configs load identically apart from `prints`. The assignment hashes Census place codes, the final-test runner uses its fixed evaluation window, and the candidate scoring runner still reads the same `holdout_windows`. The default city discovery scans only immediate YAML files, so the held-back entries stay out of that discovery. The site build reads each explicit config path relative to the catalog, including nested paths.

All 228 targeted tests in `tests/test_site.py`, `tests/test_config.py` and `tests/test_report.py` passed. A synthetic 21-city build preserved the nested config paths and verified all eleven new crash maps and PDF links, and all nine county reports. Real print coverage comes from the implementer's checks.

## Handoff, round 2

- BAY-001 fixed by verifying all 21. The weight towards a corner's own count,
  `1 - weight` in `empirical_bayes` (one value per city), was recovered from
  each ranking as (estimate - background) / (observed - background); it
  reproduces every figure quoted in earlier reviews (Berkeley 0.342, Redwood
  City 0.150, San Mateo 0.092, Mountain View 0.195, San Francisco 0.505).
  The eleven new cities: Alameda 0.121, Concord 0.206, Fairfield 0.177,
  Fremont 0.189, Hayward 0.018, Napa 0.310, Pleasanton 0.162, Richmond 0.186,
  San Rafael 0.301, Santa Clara 0.049, Santa Rosa 0.131. Hayward and Santa
  Clara fall below "about a tenth", so the sentence now gives the range for
  the 21 with those two named, dated December 2026; 15 of the 21 lie between
  a tenth and a third.

## Review, round 2 of 3

Loop `bay-cities-1`. **Round 2 verdict — Accepted.**

- **BAY-001 — Resolved.** The write-up dates the 21-city group and gives a range with the newly included low-weight fits. The catalog has 21 cities, and the rounded Hayward, Santa Clara and San Francisco examples agree with the handoff values. I checked on synthetic inputs that the recovery formula gives the own-count weight of the ranking's fixed-spread gamma blend. The underlying city weights and the count within the middle of the range come from the implementer's check of the rankings.

All 228 tests in `tests/test_site.py`, `tests/test_config.py` and `tests/test_report.py` passed from the snapshot. No new findings.
