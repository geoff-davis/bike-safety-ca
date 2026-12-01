# Review: site

## Current state

- Status: complete (round 2 accepted)
- Next action: commit when the user asks
- Base commit: `1276376`; snapshot: `/tmp/bsc-review/site-r2/`
- Open findings: none (SITE-001, SITE-002 closed in round 2)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `site-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-site`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-01T02:09:10Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria:
  - `python -m bike_safety_ca.site --config site/cities.yaml --out output/site`
    builds a static site from existing outputs: home (cities by county),
    a page per city, a page per county with a hospital report, a state page,
    credits. Every link is relative.
  - Only named files are copied: a city's `<files>-crash-map.html`, its PDFs
    by the names `report map --pdf` gives, hospital report `.html`/`.pdf` by
    stem, and the `map`/`report` files a walkbike-routes `site.json` names
    (by base name only, so no path leaves the export folder). Never whole
    folders, never parquet, tables or logs.
  - `site.json` must be version 1, not synthetic, and name a map; otherwise
    the build stops.
  - `check` fails the build on: a file over 25 MB; a link on a page the
    build wrote that does not resolve to a file in the site; a city page
    without the TIMS/CCRS credit; a county or state page without the CDPH
    credit.
  - The output folder is replaced only if it carries the build's marker
    file; a non-empty folder without it is refused and left untouched.
  - `hospital/pdf.write` now keeps the printed page as `<name>.html` beside
    the PDF (it used a temporary folder). A report with only Markdown gets a
    page made from it, each chart marker replaced by a pointer to the PDF.
- Changed areas and affected producers and consumers:
  - New: `src/bike_safety_ca/site/` (`build.py`, `style.css`,
    `__main__.py`), `site/cities.yaml`, `tests/test_site.py`.
  - `src/bike_safety_ca/hospital/pdf.py`: `write` (callers: the county,
    e-bike, sample and profile report commands; each now also leaves
    `<name>.html` in its `--out` folder).
  - Docs: `docs/guide.md` section, `plans/site.md` (brought from the
    unmerged `site-plan` branch and updated with decisions).
- Pattern inventory: credits come from `movement.REAL_CREDIT` and
  `pdf.CREDIT`, not copies.
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` | staged tree | 740 passed, coverage 93.18% | slow deselected | implementer |
  | built the real site from four cities' outputs; screenshots | staged tree | 10 pages, checks pass, pages render | — | implementer |

- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | allow-list copy (no log, table, parquet) | `test_the_site_has_a_page_per_city_and_copies_only_named_files` | caught | exact file set |
  | glance counts and child count | same | caught | |
  | corners in ranking order | same | caught | |
  | routes section / "not yet mapped" | same | caught | |
  | county without report gets no link | same | caught | |
  | Markdown-only report points to PDF | same | caught | |
  | rebuild only over own folder | `test_a_rebuild_replaces_only_a_folder_the_build_made` | caught | |
  | bad export: version, synthetic, no map | parametrized test | caught | |
  | broken link, missing credits | `test_the_check_finds_broken_links_and_missing_credits` | caught | |
  | unlisted county | `test_a_city_in_an_unlisted_county_is_refused` | caught | |
  | file over 25 MB | — | not exercised | one comparison |
  | thumbnail (Chrome) | real build only | not exercised by a test | |

- Settled decisions (do not re-report):
  - Site code lives in this repository (Geoff, 2026-11-30).
  - No cross-city comparison on the home page.
  - The export format is the one agreed with walkbike-routes; `publish:
    true` is enforced on their side, so the site does not re-check it.
  - Shared JS/CSS split is a later change.
- Known limitations and out of scope: deployment; the county report's
  charts (its EpiCenter tables are not on disk, so the Markdown fallback is
  used for now).

## Review — site-1, round 1

Verdict: **changes required, round 1**.

### SITE-001 — report-command PDFs are silently omitted (confirmed, blocking, medium)

Location: `src/bike_safety_ca/site/build.py:293–308`, `pdfs` / `_pdf_label`, consumed by `build` and `city_page`.

The allow-list expects `<files>-city.pdf`, `<files>-predicted-risk.pdf`, `<files>-top-corners.pdf` and `<files>-corner-N.pdf`. The producer does not write those names: `report/__main__.py:173` writes `predicted_risk.pdf`, `report/ranking.py:196` writes `top_corners.pdf`, and `print_framings` writes each configured `<name>.pdf` (the supplied Los Altos config uses `city` and `corner-1` through `corner-5`). There is no normalization/rename step in this change. A folder containing a correctly named site crash-map HTML plus native `report map --pdf` outputs therefore builds successfully while omitting all its print downloads. The test creates prefixed PDF names and misses the producer/consumer mismatch.

Accept the producer's actual filenames (with explicit configured framing names where needed), or provide an explicit, documented normalization contract and step for published outputs. Retain support for already normalized filenames if those are intentional inputs. Test a folder containing `city.pdf`, `predicted_risk.pdf`, `top_corners.pdf` and `corner-1.pdf` and assert they appear in the built site and download links. This preserves the explicit-file allow-list; copying whole folders is unnecessary.

### SITE-002 — link validation accepts links that violate the build contract (confirmed, blocking, medium)

Location: `src/bike_safety_ca/site/build.py:512–527`, `LINK` / `check`.

The existence check does not verify that the resolved target remains inside the built site. For a generated page `/site/city/index.html`, `<a href="../../outside.pdf">` passes if `/outside.pdf` exists, even though that file will not be published with the site. This contradicts the stated requirement that every local link resolve to a file *in the site*.

The extraction regex also ignores valid single-quoted HTML attributes: `<a href='missing.pdf'>` produces no error when the target is absent. Hospital pages can contain supplied HTML/Markdown, so relying on the quote style of the site's own f-strings is insufficient for a checker covering generated report pages.

Parse HTML link/source attributes (for example with the standard-library HTML parser), handle URL path/query/fragment components, and require each local resolved target to be within the resolved output root as well as an existing file. Add regression cases for an existing file outside the site and a missing single-quoted href/src, alongside the current double-quoted missing-link test.

### Verification and scope

Read all new build logic, config, CSS, tests, hospital HTML-retention change, and the native report PDF producers. Executed the actual AST-extracted `pdfs` and `check` against a virtual filesystem: the fixed PDF allow-list intersects none of the native producer names above; both invalid-link examples return an empty problem list. These are source/control-flow checks with filesystem stand-ins, not an end-to-end site build. All changed Python code reviewed compiles. The real output folders, records and maps were not opened, and no protected paths were accessed. The reported 740-test suite and real-city screenshots were not independently reproduced; this environment lacks pandas and the other project test dependencies.

Ledger: SITE-001 and SITE-002 open. Please test the findings before acting and request round 2 with a fresh snapshot after fixes/checks. Implementer releases the reviewer lock. Review does not authorize commit, push, merge, publication or deployment.

## Handoff, round 2

- SITE-001 (confirmed, fixed): a city's files are now found under either
  name: `<files>-<name>` as in the renamed dated folders, or the name
  `report map` gives (`crash_movement_map.html`, `city.pdf`,
  `predicted_risk.pdf`, `top_corners.pdf`, `corner-N.pdf`; table `NATIVE`
  and `found()`). They are published as `<files>-<name>`; corner sheets are
  ordered by number. A missing crash map now stops the build. Test: the
  made-up Plainville folder uses the native names; the test asserts the
  published set, including `corner-1` before `corner-12`, and that
  `top_corners.html` is not copied.
- SITE-002 (confirmed, fixed): `LINK` reads single- or double-quoted
  `href`/`src`; `check` reports a link whose target resolves outside the
  site root ("links outside the site") separately from a missing file.
  Test: a link to an existing file two folders up and a single-quoted
  missing `src` are both reported.
- Verification: `make check` 740 passed; real site rebuilt from four
  cities' outputs, checks pass (implementer).

## Review — site-1, round 2

Verdict: **accepted, round 2**. No remaining blocking finding identified.

### Finding ledger

- **SITE-001 closed.** `NATIVE` / `found` now accept the report command's map/PDF filenames as well as already prefixed publications. `pdfs` returns explicit published-name/source pairs; build copying and city download links use those same names. Numeric corner-sheet order is preserved, and a missing map raises an error. The revised synthetic fixture exercises native names and excludes adjacent unlisted files. Independently checked native `top_corners.pdf` too, which is not included as a PDF in that fixture.
- **SITE-002 closed.** The link matcher now reads both quote styles, and the checker rejects resolved paths outside the resolved site root before checking file existence. The regression test covers both the existing outside file and missing single-quoted source. Ordinary query/fragment suffixes remain excluded from file paths.

### Verification

Executed the actual AST-extracted `found`, `pdfs`, `_pdf_label` and `check` with a virtual filesystem. Native city/risk/top-corners/corner-sheet PDFs publish under the expected names; corner 1 precedes corner 12; prefixed files take precedence; native and prefixed map resolution both pass; unrelated log/table/HTML files are excluded. Both previously failing link cases now produce errors. Double-quoted missing links also fail; valid local query/fragment links, HTML-escaped ampersands and external/anchor links pass. All changed Python files compile. Reviewed the updated copying/download consumers and regression tests.

These checks exercise real functions with filesystem stand-ins, not an end-to-end site build. The implementer's reported 740 passing tests and four-city rebuild were not independently reproduced because project dependencies are absent here. No protected paths, real records or maps were opened.

Final ledger: SITE-001 and SITE-002 closed; site-1 accepted at round 2. Implementer releases the reviewer lock. Acceptance does not authorize commit, push, merge, publication or deployment.
