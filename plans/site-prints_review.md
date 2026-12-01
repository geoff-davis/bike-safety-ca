# Review: site-prints

## Current state

- Status: complete (site-prints-1 accepted at round 2; site-prints-2 accepted at round 1)
- Next action: commit when the user asks
- Base commit: `3a775bc`; snapshot: `/tmp/bsc-review/site-prints-2-r1/`
- Open findings: none (SITEP-001, SITEP-002 closed in round 2)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `site-prints-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-site-prints`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-01T03:26:40Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria:
  - A city in `site/cities.yaml` may name its city config (`config:`,
    relative to `cities.yaml`, since configs live in the repository while
    outputs live under `--root`). The site then publishes each framing in
    the config's `prints:` as `<files>-<name>.pdf`, in the config's order,
    followed by the risk map and the top-corners list. Framings the folder
    holds but the config does not list are not published.
  - Labels: `city` is "Crash map"; `corner-N` is "Ranked corner N", plus
    ": <at>" when the framing names an intersection; another framing with
    `at` is "<at> (map)"; otherwise its name in words ("Old town (map)").
    A `view: risk` framing adds ", predicted risk".
  - A city without `config:` keeps the behaviour merged in #45 (opening view,
    any `corner-N` found, risk map, top corners).
  - A framing named `predicted-risk` or `top-corners` (the site's own
    published names) is refused at load, so no download silently replaces
    another. (`predicted_risk`/`top_corners` are already refused by the
    config's own check.)
  - `config.prints_of(path)`: reads only `prints:` from a city config and
    checks it with the existing `_prints`, without requiring the rest of
    the config to be complete.
  - `site/cities.yaml` now points at the `_2026-12-01` outputs (rebuilt
    with the map margin and compact streets) and at each city's config.
- Changed areas: `src/bike_safety_ca/site/build.py` (`City.prints`, `load`,
  `pdfs`, `_pdf_label`), `src/bike_safety_ca/config.py` (`prints_of`),
  `site/cities.yaml`, `tests/test_site.py`, `docs/guide.md`.
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` | staged tree | 744 passed | slow deselected | implementer |
  | real site build from the four rebuilt outputs | staged tree | 10 pages, checks pass; San Francisco offers Downtown, Los Altos labels corners 1–5 by street | — | implementer |

- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | config framings published in order, unlisted corner-9 left out | `test_the_site_has_a_page_per_city_and_copies_only_named_files` | caught | exact file set |
  | labels: corner with at, named framing, risk view | same | caught | |
  | city without config: old behaviour | same (Plainville) | caught | |
  | clashing framing name refused | `test_a_framing_named_like_the_risk_map_is_refused` | caught | |

- Settled decisions (do not re-report): those in `plans/site_review.md`;
  the outputs folder dates are data-side and not checked by tests.
- Known limitations: none known.

## Review — site-prints-1, round 1

Verdict: **changes required, round 1**.

### SITEP-001 — an empty configured framing list publishes unlisted framings (confirmed, blocking, medium)

Location: `src/bike_safety_ca/site/build.py:94–95` (`load`, plus `City.prints` default) and `:329–337` (`pdfs`).

A city with `config:` pointing to `prints: []` should publish none of the folder's discretionary framings; only the risk map and top-corners list remain eligible. Instead, the empty tuple returned by `prints_of` is indistinguishable from having no `config:`. `if city.prints` takes the legacy branch, publishing `city.pdf` and every discovered `corner-N.pdf`, including framings explicitly removed from the config. The same happens when a named config has no `prints` key. This violates the new rule that framings absent from the config are not published.

Concrete case: named city config contains `prints: []`; output folder retains `city.pdf`, `corner-9.pdf`, `predicted_risk.pdf` and `top_corners.pdf`. Current `pdfs` returns all four, including unlisted corner 9. Preserve the distinction between no config and a config with zero framings (for example optional tuple or an explicit config-present flag). Apply discovery only to the no-config case, and test both cases with leftover city/corner PDFs present. Ensure label/validation loops accommodate the representation.

### SITEP-002 — a city framing's risk view is labelled as a crash map (confirmed, blocking, low)

Location: `src/bike_safety_ca/site/build.py:348–356`, `_pdf_label`.

`_prints` accepts `{name: city, view: risk}` and the producer prints that framing in predicted-risk mode. However `_pdf_label('example-city.pdf', city)` returns the fixed `Crash map` before looking up the framing or its view, so the label omits the required predicted-risk indication. Generic and corner framings correctly include it. This is a content-label error for a supported configuration and breaks the stated rule that risk framings identify their view.

Determine a framing's view before returning its fixed city label and include the risk qualifier when applicable. Keep the existing label for a default crash-view city framing, and add a regression for both views.

### Verification

Executed actual AST-extracted `_prints`, `found`, `pdfs` and `_pdf_label` with standard-library dataclasses and virtual filesystem paths. Confirmed empty/missing prints both return `()`, that the empty configured case selects the unlisted city/corner files above, and that a validated city/risk framing returns only `Crash map`. Nonempty configured selection, order, exclusion of unlisted corner 9 and a generic risk-view label passed as controls. All three changed Python files compile. Read the config-relative path handling, collision guard, updated YAML and tests.

The checks use actual functions with filesystem stand-ins, not an end-to-end site build. The implementer's reported 744 passing tests and real-city rebuild were not independently reproduced. No protected paths, records or real maps were opened.

Ledger: SITEP-001 and SITEP-002 open. Please test the findings before acting and request round 2 with a fresh snapshot after fixes/checks. Implementer releases the reviewer lock. Review does not authorize commit, push, merge, publication or deployment.

## Handoff, round 2

- SITEP-001 (confirmed, fixed): `City.prints` is `None` when the city
  names no config and a tuple (possibly empty) when it does; `pdfs` uses
  discovery only for `None`. Test: a config with `prints: []`, and one with
  no `prints` key, publish none of the folder's leftover city, corner and
  other framings, and the page has no "Print versions" section.
- SITEP-002 (confirmed, fixed): `_pdf_label` looks up the framing before
  labelling `city`: crash view "Crash map", risk view "Opening view (map,
  predicted risk)". Test: both views.
- Verification: `make check` 748 passed; real site rebuilt, checks pass
  (implementer).

## Review — site-prints-1, round 2

Verdict: **accepted, round 2**. No remaining blocking findings identified.

- **SITEP-001 closed:** no config is represented by `None`, while a named config produces a tuple even when empty. Discovery runs only for `None`; empty configurations therefore exclude leftover city/corner/custom PDFs while retaining eligible fixed risk/top-corners reports. Checked all `city.prints` consumers: validation and label lookup handle `None`. New tests cover both an empty prints list and a missing prints key.
- **SITEP-002 closed:** framing lookup precedes the city label. A city/risk framing is now labelled `Opening view (map, predicted risk)`; its crash-view counterpart retains `Crash map`. The added parameterized regression covers both.

Executed the actual AST-extracted `found`, `pdfs` and `_pdf_label` against virtual files. Verified empty configured selection, retained fixed reports, legacy no-config discovery, both city-view labels, configured order, exclusion of unlisted leftovers and a custom intersection/risk label. All passed. All three changed Python files compile. No further correctness regression found in the revised logic and tests.

These are focused real-function checks with filesystem stand-ins, not an end-to-end site build. The reported 748-test suite and real-city rebuild were not independently reproduced because project dependencies are absent. No protected paths, real records or maps were opened.

Final ledger: SITEP-001 and SITEP-002 closed; site-prints-1 accepted at round 2. Implementer releases the reviewer lock. Acceptance does not authorize commit, push, merge, publication or deployment.

## Loop site-prints-2

- Round 1 of at most 3; implementer `bsc-implementer-2` (pane `wF:p4`);
  reviewer `bsc-reviewer`; expires (UTC) `2026-12-01T05:52:32Z`.

### Handoff, round 1

Added on top of the change accepted in site-prints-1 (review the whole staged
diff, the new parts are these):

- `site/cities.yaml`: Los Altos lists two walkbike-routes exports
  (`routes:`, outside both repositories, relative to `--root`). walkbike-
  routes marks them `publish: true` (its PR #52). Contents checked by the
  implementer, not by the reviewer (outside the snapshot): version 1, not
  synthetic, `files: {map}` only; the maps' data hold no crash rows (crash
  arrays empty), no home points (homes only as 150 m grid cells, per their
  `docs/site-export.md`), and are 4.0 and 9.0 MB.
- `city_page`: each study shows its own `credits` in full, under "Sources
  for this study" (a `<details>` list), instead of one merged, deduplicated
  line at the foot; the foot keeps the crash and OpenStreetMap credits.
- `credits_page`: the fixed credits, then a section per study listing its
  credits in full (no deduplication across studies).
- `check`: a city page must contain every credit of each of its studies
  ("lacks a routes study credit").
- Tests: the page shows the study's sources; the credits page has the
  study's section; removing a study credit from the page is reported.
- Verification: `make check` 748 passed; real build with both studies:
  checks pass, 13 MB; page checked by screenshot (implementer).

## Review — site-prints-2, round 1

Verdict: **accepted, round 1**. No blocking correctness findings identified.

Reviewed the whole staged diff, including the previously accepted framing selection/labels and the new route configuration and credit rendering/checking. SITEP-001 and SITEP-002 remain closed: optional framing state and risk-view labelling retain their fixes. The two new route paths remain relative to `--root`; they were inspected as config strings only, not followed.

City pages now render each study's complete escaped credit list beneath that study; the footer retains the fixed crash/OpenStreetMap credits. The credits page renders a separate city/study heading and source list for each study without cross-study deduplication. The new checker applies study-credit presence checks to the corresponding city index page. No new change to route-file copying or the settled export/publication contract was found.

Executed the actual AST-extracted city-page, credits-page, shell and check functions with synthetic two-study metadata and virtual files. Confirmed two source sections, repeated shared sources retained twice, escaping of ampersands/angle brackets/apostrophes, retained baseline credits, successful checking of a complete page, rejection after removing a study's unique credit, and no-study behavior. All three changed Python files compile. These are real-function checks with stand-ins for data access, not an end-to-end build.

The reported 748-test suite, real-site screenshot/build, export sizes and contents were not independently reproduced. The external walkbike-routes exports and their source documentation were not opened; their content/publication assertions are implementer-supplied evidence, not independently verified conclusions of this review. No protected paths, records or real maps were opened.

Ledger: no new findings; SITEP-001 and SITEP-002 remain closed. Site-prints-2 accepted at round 1. Implementer releases the reviewer lock. Acceptance does not authorize commit, push, merge, publication or deployment.
