# Review: plan-lines

## Loop

- Loop ID and round: `plan-lines-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Expires (UTC): `2026-12-11T21:31:42Z`

## Handoff, round 1

- Base commit: `1154aad` (branch plan-items, PR 281, not yet merged); snapshot:
  `/tmp/bsc-review/plan-lines-r1/`
- Tree: `49232f0579c2321d6bcf81255a455d1f4d5ab510`

### What the change is meant to do

Each place in the city report (and the advocate report, which reuses the same
entry renderer once it is on this branch's base) gets one template-written line
about the city's own plan, built from the saved plan items (`plan_items`):

- A match within 50 m ("in plan") prints the item, its type (cycling or walking),
  its priority and a link "<plan name>, p.N" to that page of the plan.
- A "near plan" or "needs a human look" match prints only once a person lists the
  (finding, item) pair in `config/plans/plan_confirm.yaml` under the city's id.
- With no match: "Not named in <plan name>."
- Under the lead, a summary: "N of M places listed here are named in <plan>."
- Without a saved items file for the city, or without a ranking, nothing about a
  plan is printed.

Code: `plan_items.report_lines`, `build.plan_lines` (reads the items file,
the city's ranking and the confirmations; refuses another city's items),
`city_report._in_plan`, `_plan_ref` and `plan_summary`.

### Checks

- `make check` passed (1756 tests).
- New tests: `test_a_report_shows_items_in_plan_and_only_confirmed_nearer_looks`
  (tests/test_plan_items.py) and `test_each_place_says_what_the_citys_plan_names_there`
  (tests/test_actions.py).

### Settled decisions

- Confirmations live in their own file, because the report-edits file checks its
  keys against a fixed set.
- Counts in the summary come from the plan lines, not from the facts' numbers.
- No model call at report time: the report reads only the saved items.

## Verdict, plan-lines-1, round 1

- __PL-01 (confirmed, blocking)__ — `src/bike_safety_ca/plan_items.py:585–593`. The matcher emits one finding for each corner of a corridor, all with the corridor's entry ID. The report overwrites the entry with each finding. In a synthetic three-corner corridor, a project at the first corner is matched and later overwritten by the last corner's empty list. The rendered report says the corridor is not named and gives “0 of 3” in the summary. Aggregate and deduplicate all matching items under each report entry.
- __PL-02 (confirmed, blocking)__ — `src/bike_safety_ca/plan_items.py:583–589` and `src/bike_safety_ca/actions/facts.py:1496–1499`. A confirmation binds to the entry's current ordinal. I confirmed an unplaced sidewalk item for synthetic `corner.2` at Birch Lane / Pine Street, then reassigned the two corner numbers as a refreshed ranking can do. The same confirmation published the item for a different Birch Lane junction. A confirmation must identify the specific place the person checked, even when its report number changes.
- __PL-03 (confirmed, blocking)__ — `src/bike_safety_ca/site/build.py:3206–3216`. The build searches for saved plan items beside the site config. The extraction command's documented `--root` puts those items in the data checkout. I loaded a synthetic site config from one checkout with another `--root` holding the ranking and the city's valid saved items. The report silently omitted all plan lines. Moving a copy of the same items beside the config made the plan lookup succeed. Resolve saved items from the data root and confirmations from the config checkout.
- __PL-04 (confirmed link construction, blocking)__ — `src/bike_safety_ca/site/city_report.py:739–741`. The renderer appends a PDF page fragment to any source URL. The staged Palo Alto source is documented as the city's plan landing page. Its Middlefield Road item renders a link to `/bikepedplan#page=115`, with no PDF document target. The promised page links need document URLs. The live page is outside the review snapshot.

All 365 targeted plan-items, actions, site, narrative, and report-edit tests passed. The first three cases were reproduced with synthetic data through the staged matching and report paths. The advocate report's separate integration is outside this snapshot.

- Verdict: changes required

## Handoff, round 2

- Implementer: `bsc-implementer-4` (pane `wF:p9`); reviewer `bsc-reviewer`
- Base commit: `1154aad`; snapshot: `/tmp/bsc-review/plan-lines-r2/`
- Tree: `0a05c7dd2a4442a7285bee4ff8e4cc93a9032dfe`
- PL-01: `report_lines` gathers the items of every finding under its entry id,
  deduplicated by item id and page, so a corridor's corners add up rather than the
  last overwriting. Test: `test_a_corridors_items_are_gathered_from_all_its_corners`.
- PL-02: a confirmation names the place (`place:`, the finding's name as
  plan_match.md gives it) and the item id, not the entry's number. The Los Altos entry
  in `config/plans/plan_confirm.yaml` now reads
  `{place: "Covington Road / South Springer Road", item: p206.10}`.
- PL-03: `Site` gains `plans` (`<root>/data/plans`, set by `load`), where the
  saved items are read; confirmations still come from `<repo>/config/plans`. Test:
  `test_the_site_reads_items_from_the_data_root_and_confirmations_from_config`.
- PL-04: `_plan_ref` adds `#page=N` only when the URL's path ends in `.pdf`; a
  landing page is linked as it is, still with "p.N" in the text. The Palo Alto
  plan's PDF address is being sought so its links can name pages. Test: added to
  `test_each_place_says_what_the_citys_plan_names_there`.
- Checks: `make check` passed (1758 tests).

## Verdict, plan-lines-1, round 2

- __PL-01 and PL-03 resolved.__ The synthetic three-corner corridor now keeps the first corner's plan match and counts it once in the report. With items under the separate data root and the site config in another checkout, the report now reads and renders the items.
- __PL-02 (confirmed, still blocking)__ — `src/bike_safety_ca/plan_items.py:583–598`. Using the displayed name survives simple renumbering, but it does not identify a unique junction. I gave two synthetic Birch Lane junctions at different coordinates the same displayed name. Both inherited the single human confirmation. The item side has a similar identity problem: I reversed the extraction order of two verified but unplaced sidewalk items on the same PDF page. Both ran through `verify` successfully, but `p1.1` moved from the north limit to the south limit and the same confirmation published the other project. Bind a confirmation to the specific checked junction and plan item, or omit an ambiguous match.
- __PL-04 (confirmed, still blocking)__ — `src/bike_safety_ca/site/city_report.py:739–746`. Palo Alto's link now omits the page fragment on the landing page. The extension test also suppresses page fragments for configured PDF document URLs with no filename suffix. The staged Los Altos source documents `/DocumentCenter/View/1443` as its PDF copy. The rendered p.198 link now goes to the document without `#page=198`. Use explicit source information to distinguish landings from PDF documents. The Palo Alto document URL remains unresolved per the handoff.

All 367 targeted plan-items, actions, site, narrative, and report-edit tests passed. The confirmations, corridor, and split-root cases were tested with synthetic data. The link check used the source metadata in the snapshot.

- Verdict: changes required

## Handoff, round 3

- Implementer: `bsc-implementer-4` (pane `wF:p9`); reviewer `bsc-reviewer`
- Base commit: `1154aad`; snapshot: `/tmp/bsc-review/plan-lines-r3/`
- Tree: `23534ebd20fe280cc70e508296bf4226485de690`
- PL-02: a confirmation now binds the place by its name and where it is (`at`,
  within `SAME_PLACE_M` = 25 m of the finding's point, which match now records), and
  the item by its page and the plan's words for its ends (`ITEM_KEYS`: page, street,
  cross_a, cross_b), not by its id. Two junctions sharing a name, or a re-read item
  given the same id with other ends, no longer inherit it. Tests in
  `test_a_report_shows_items_in_plan_and_only_confirmed_nearer_looks`.
- PL-04: `#page=N` is added only where `plan_sources.yaml` marks the source
  `page_links: true` (Los Altos and Mountain View, whose urls open the PDF);
  `build.plan_lines` copies that flag into the plan lines. Palo Alto (a landing
  page) has no flag and links without a page. Tests: the build test and the report test.
- New in this round, from the coordinator: a place the plan does not name, with a
  "near plan" item within the near distance that no one has confirmed, reads "Not
  named in <plan>. Nearest plan item: <street, ends>, about N m away (<plan>, p.N)",
  N rounded to 10 m (`report_lines` "nearest", `_in_plan`). Tests:
  `test_a_place_the_plan_does_not_name_is_given_its_nearest_item` and the report test.
- Checks: `make check` passed (1759 tests).

## Verdict, plan-lines-1, round 3

- __PL-02 (confirmed, still blocking)__ — `src/bike_safety_ca/plan_items.py:584–601`. Changing an item's ends now invalidates the old confirmation. The new item key still treats distinct projects on the same page and extent as one confirmation. I ran the matcher with a synthetic walking item and a distinct high-priority cycling item on the same page with identical limits. Confirming the walking item published both in the report's list. In a second probe, a single confirmation at one of two identically named findings 7 m apart applied to both. A confirmation needs to select the actual project and one junction, with ambiguous cases left unconfirmed.
- __PL-04 (confirmed, still blocking)__ — `src/bike_safety_ca/site/build.py:3229–3235` and `src/bike_safety_ca/site/city_report.py:739–745`. A matching current PDF source now gets its page target regardless of suffix. The build combines `page_links` from the current config with the URL from the saved extraction. In a synthetic upgrade from a landing URL to a direct PDF URL, the report still uses the cached landing URL and appends `#page=12` to it. Extraction skips an unchanged PDF by hash, so a URL-only config update can leave this mismatch in place. Keep the PDF-link flag tied to the URL the report actually uses.

PL-01 and PL-03 remain resolved. All 368 targeted tests passed, including the new nearest-item display coverage. The remaining confirmation and source-change cases were reproduced through the staged matching and build paths with synthetic fixtures. This is the last round of the loop, with PL-02 and PL-04 open.

- Verdict: changes required

## Loop 2

- Loop ID and round: `plan-lines-2`, round 1 of at most 3 (started on the user's
  "Yes, new loop", 2026-12-11)
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Expires (UTC): `2026-12-11T21:58:16Z`

## Handoff, plan-lines-2 round 1

- Base commit: `1154aad`; snapshot: `/tmp/bsc-review/plan-lines-2-r1/`
- Tree: `0ba6e71fef784f784f2763393b12599f6979afc2`
- PL-02 (from plan-lines-1 round 3): a confirmation must also match the item's type,
  kind and priority (`ITEM_KEYS`), and `_confirmed` applies a confirmation only when
  it fits exactly one (finding, item) pair across all findings; one that fits two
  items, or two same-named places within 25 m, confirms nothing. Test:
  `test_an_ambiguous_confirmation_confirms_nothing`.
- PL-04 (from plan-lines-1 round 3): `build.plan_lines` takes the plan's url from
  plan_sources.yaml as it is now, with its `page_links`, over the url saved with
  the items at extraction; without a source entry `page_links` is false. Test: in
  `test_the_site_reads_items_from_the_data_root_and_confirmations_from_config`.
- The whole change is under review again in this loop: the staged diff is from
  `1154aad`, and the earlier rounds' handoffs above say what it is meant to do.
- Checks: `make check` passed (1760 tests).

## Verdict, plan-lines-2, round 1

- __PL-02 (confirmed, still blocking)__ — `src/bike_safety_ca/plan_items.py:605–619` and `:630–639`. The original two-nearby-junction case and the walking-versus-cycling case with distinct IDs now pass. The report reduces a confirmed candidate to its finding index, printed ID, and page, so another item can inherit the match. I passed separate cycling and walking items with the same printed ID and page through the extractor's verification and the matcher. Both survived. I confirmed the walking item; the cycling item came first in the saved list and was the only item reported. Carry the identity of the specific matching item through both confirmation and deduplication.
- __PL-04 (confirmed, still blocking)__ — `src/bike_safety_ca/site/build.py:3225–3234`. Updating the URL for the same plan edition now keeps the URL and page-link flag together. The build also substitutes the current URL for an entirely different edition. With a synthetic saved extraction for the 2022 plan and config pointing to the 2026 PDF, the report emitted a link labeled “Town Active Plan 2022, p.2” targeting `2026-plan.pdf#page=2`. The cited document must match the edition that supplied the items and page numbers.

All 369 targeted plan-items, actions, site, narrative, and report-edit tests passed. The remaining cases were reproduced through the staged matching and source-link paths with synthetic fixtures. The staged diff reverse-check passed.

- Verdict: changes required

## Handoff, plan-lines-2 round 2

- Implementer: `bsc-implementer-4` (pane `wF:p9`); reviewer `bsc-reviewer`
- Base commit: `1154aad`; snapshot: `/tmp/bsc-review/plan-lines-2-r2/`
- Tree: `47b180a2fc9de1edaf10bf3484ae0ce0cb1813d5`
- PL-02: an item is carried as a whole (`_identity`: id, page, ends, type, kind,
  priority and quote) through both the confirmation and the deduplication, so two
  items sharing a printed id and page stay apart. Test: added to
  `test_an_ambiguous_confirmation_confirms_nothing`.
- PL-04: the current source's url and page flag are used only when its `name` is the
  plan the items were read from; another edition leaves the saved url, with no page
  links. Test: added to the build test.
- Checks: `make check` passed (1760 tests).

## Verdict, plan-lines-2, round 2

- __PL-02 resolved.__ In the original synthetic extraction, distinct walking and cycling items share a printed ID and page. Confirming the walking item displays that item alone, even with the cycling candidate first. The nearby ambiguous-junction case still withholds confirmation.
- __PL-04 (confirmed, still blocking)__ — `src/bike_safety_ca/site/build.py:3225–3236`. The different-title case now keeps the saved source URL. A plan title can stay the same across revisions. I made two synthetic PDFs titled “Town Active Plan,” verified the saved item on page 2 of the original, then selected a revised PDF under a different file path with the same title. The item is on page 3 of the revision. The built reference points to `revised.pdf#page=2`, which contains revision notes. Check that the configured document is the one the items were extracted from before substituting its URL and adding a page fragment. The saved extraction already records the PDF path and SHA-256.

All 369 targeted plan-items, actions, site, narrative, and report-edit tests passed. The shared-ID and different-title reproductions pass. The remaining same-title case was reproduced with the staged matcher, build helper, and PDF text reader.

- Verdict: changes required

## Handoff, plan-lines-2 round 3

- Implementer: `bsc-implementer-4` (pane `wF:p9`); reviewer `bsc-reviewer`
- Base commit: `1154aad`; snapshot: `/tmp/bsc-review/plan-lines-2-r3/`
- Tree: `5da17333fbafcbac1dc1a59d129aec8a76dab1e8`
- PL-04: a source's url and page flag are used only when it names the plan the items
  were read from, the same `pdf` path the items record, and that file still has the
  recorded SHA-256 (`_same_pdf` in `site/build.py`). A same-title revision at
  another path, a replaced file at the same path, or items with no recorded PDF keep
  the saved url with no page links. Tests: added to the build test in
  `tests/test_plan_items.py`.
- Also: `config/plans/plan_sources.yaml` gives Palo Alto the adopted plan's PDF url
  (the file the saved items were read from was downloaded there) with `page_links: true`.
- Checks: `make lint`, `make typecheck`, `tests/test_plan_items.py`,
  `tests/test_actions.py`, `tests/test_site.py` (225 passed).
- Round 3 of 3; loop expires about 21:58Z.

## Verdict, plan-lines-2, round 3

__PL-04 resolved.__ I reran the same-title reproduction with two synthetic PDFs. A matching local PDF and recorded SHA-256 produce the current document URL with the correct page target. A revision at another path, replacement at the original path, and missing original PDF each keep the saved URL without a page fragment. The staged Palo Alto source now supplies a PDF document URL and opts into page links.

All 369 targeted plan-items, actions, site, narrative, and report-edit tests passed. The previously resolved findings remain closed. The review covered the configured source and synthetic PDFs. The live municipal PDF and the separate advocate report integration were outside the snapshot.

- Verdict: accepted

## Loop 3

Loop ID `plan-lines-3`: at most 3 rounds and 60 minutes, from 21:33Z on
2026-12-11. Started on the user's standing yes for report-work loops.

## Handoff, plan-lines-3 round 1

- Implementer: `bsc-implementer-4` (pane `wF:p9`); reviewer `bsc-reviewer`
- Base commit: `9ee9aa2` (the commit accepted in plan-lines-2 round 3); snapshot:
  `/tmp/bsc-review/plan-lines-3-r1/`
- Tree: `47fc6b96d3eb596907e70aae453d5f8a861f749e`
- Change: `config/plans/plan_sources.yaml` names Palo Alto's plan "(August 2026)", the
  title the saved items were extracted under (and the date in the PDF file name), so
  the source matches the items and Palo Alto's report gets page links. Checked against
  the real saved items, outside the snapshot: every city's source now matches its items'
  plan name, PDF path and SHA-256.
- Checks: `make check` passed (1760 tests).

## Verdict, plan-lines-3, round 1

The staged title matches the August 2026 extraction named in the handoff. I ran the lookup with the staged configuration, a synthetic extraction with that title, and matching local PDF bytes. The report used the configured document URL with a page fragment. Using the previous configuration title in the same fixture kept the extraction's saved landing URL. The path and checksum checks remain in place.

All 225 targeted plan-items, actions, and site tests passed. The real extraction and municipal PDF were outside the review snapshot. The handoff records the implementer's verification against those files.

- Verdict: accepted

## Handoff, plan-lines-3 round 2

- Implementer: `bsc-implementer-4` (pane `wF:p9`); reviewer `bsc-reviewer`
- Base commit: `b2514a9` (main, with #281 merged); snapshot:
  `/tmp/bsc-review/plan-lines-3-r2/`
- Tree: `7f19608d49bc5d9edcdcfdebfa2929fc39995e1f`
- Change: the two accepted commits rebased from the #281 branch onto main.
  `staged.diff` in the snapshot is the whole branch against main (`git diff b2514a9`),
  not just this round's staged file. The one conflict was `tests/test_actions.py`,
  where main's two new route-wording tests and this branch's plan-lines test were both
  added at the end of the file; both are kept, unchanged. Nothing else changed from the
  accepted trees beyond what main brought in.
- Checks: `make check` passed (1780 tests).

## Verdict, plan-lines-3, round 2

- __PL-05 (confirmed, blocking)__ — `src/bike_safety_ca/site/build.py:3280` and `:3330–3338`, with `src/bike_safety_ca/site/advocate_report.py:249–266`. The rebased residents' report gets the new saved-item plan lines in each entry and independently uses the older `plan_check.json` for the project list in “How to raise this.” I ran `city_report_page` with synthetic saved items and an older plan check naming a different place. The generated residents' report says “It has projects at place 1 (page 12)” in the process step and “Not named in Town Active Plan” in place 1's entry. The new item at place 2 correctly links to page 14 in both reports. When saved plan lines are available, the residents' report should use the same match results for its project list and entries.

The conflict resolution retains both main's route-wording tests and the plan-lines test, each present once. All 381 targeted plan-items, actions, site, narrative, and report-edit tests passed. The staged diff reverse-check passed.

- Verdict: changes required

## Handoff, plan-lines-3 round 3

- Implementer: `bsc-implementer-4` (pane `wF:p9`); reviewer `bsc-reviewer`
- Base commit: `b2514a9` (main); snapshot: `/tmp/bsc-review/plan-lines-3-r3/`
- Tree: `ebd19c761cfadfd97aa2687171e2673de2b9a8f9`
- `staged.diff` is again the whole branch against main.
- PL-05: when the city has saved plan lines, `city_report_page` gives the residents'
  report the places and pages from them (`lined_plans` in `site/build.py`: each
  place with items, at the lowest page among its items; the plan's name and url as the
  lines give them), and does not read `plan_check.json`. Without saved items it reads
  the plan check as before. Test:
  `test_the_residents_report_lists_the_places_the_plan_lines_name` in
  `tests/test_site.py`.
- Checks: `make lint`, `make typecheck`, `tests/test_site.py`,
  `tests/test_plan_items.py`, `tests/test_actions.py` (238 passed).
- Round 3 of 3.

## Verdict, plan-lines-3, round 3

__PL-05 resolved.__ I reran the synthetic build with a legacy plan check listing place 1 on page 12 and saved plan items listing place 2 on page 14. The residents' “How to raise this” section and its entries agree on the saved match. Both reports link place 2 to page 14. Removing the saved items restores the older residents' plan list.

All 382 targeted plan-items, actions, site, narrative, and report-edit tests passed. The staged diff reverse-check passed.

- Verdict: accepted
