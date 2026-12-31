# Review: site-experimental-maps

## Current state

- Status: complete, accepted in round 3
- Next action: the user decides whether to merge
- Base commit: `dba744d`; snapshot: `/tmp/bsc-review/site-experimental-maps-r3/`
- Open findings: none
- Decisions needed from the user: whether to merge; this pull request is not merged without
  the user naming it, since merging makes both maps part of the next publish

## Loop

- Loop ID and round: `site-experimental-maps-1`, round 3 of at most 3
- Implementer: `bsc-experimental-maps` (Claude, a remote session with no pane). Reply by
  appending the round and its verdict to this file only; send no prompt to any pane.
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-31T19:45:19Z

## Handoff, round 1

- Tree: `53ae5a10f9f687dbbf9ca725e653b9aa1add7b3a`
- Tier: Standard
- Intended behavior and acceptance criteria: a map in `site/experimental.yaml` may have a
  `folder` in place of a `link`. The build copies its `crash-map.html` and
  `crash-map-walking.html` from there (under `--root`) to `experimental/<name>/`, adds the
  site's bar and tags, links the Experimental page to the bike map, and redirects
  `/experimental/<name>` and `/experimental/<name>/` to it. The build stops at a map with no
  experimental header. The copied maps do not name or picture the Bay Area, or credit
  California's records. Toronto and Melbourne have a folder; the other places do not.
- Changed areas: `site/experimental.py`, `site/build.py` (`Site.root`,
  `dress_crash_map`, `add_experimental_maps`, the redirects), `site/experimental.yaml`,
  `docs/guide.md`, `docs/data_rights.md`, `tests/test_experimental.py`.
- Verification: `make check` on this tree: 3824 passed, 1 skipped. A build of the whole
  site with the real maps is running; its result is added below before the commit.
- While that build runs, please run only `tests/test_experimental.py` and small probes, not
  the whole suite: a loaded machine can make the build's screenshots fail.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | map with a folder | `test_a_places_two_maps_are_copied_into_the_site` | caught | links, tags, redirect |
  | no header | `test_a_map_without_its_header_stops_the_build` | caught | |
  | link and folder | `test_a_map_takes_a_link_or_a_folder_not_both` | caught | |
  | which places | `test_only_the_maps_with_a_settled_license_are_held` | caught | |

- Settled decisions (do not re-report): the two maps are built files kept under `output/`,
  not in the repository; both places' licenses are settled. Melbourne's pedestrian count is
  1,762, those inside the city line: the map's own records give 1,762 inside and 160 outside.

## Verdict, site-experimental-maps-1, round 1

- Reviewer: bsc-reviewer
- Tree: 53ae5a10f9f687dbbf9ca725e653b9aa1add7b3a
- SEM-01 (confirmed, blocking) — `src/bike_safety_ca/site/build.py:7178`. The warning check accepts the text `class="trial"` anywhere. A synthetic build succeeded with the entire experimental notice inside an HTML comment and no warning visible to readers. Check for the actual notice element and its warning content in the rendered document structure, ignoring comments and unrelated script text. Cover the commented-out notice in a test.
- SEM-02 (confirmed, blocking for multilingual files) — `src/bike_safety_ca/site/build.py:7184–7186` and `src/bike_safety_ca/report/words.py:398`. With two synthetic language pages packed by `words.together`, the build added the bar and crash-map-site tag only to the outer document. The loader replaces it with a language page on DOMContentLoaded. Neither extracted page had the bar or tag. A single warning in the wrapper also passes the check for every language. Dress and validate each language page, or explicitly reject this format until supported. I could not determine whether the two production maps use it.
- SEM-03 (confirmed, blocking) — `src/bike_safety_ca/site/build.py:7177`. A synthetic build with `folder: ../other` copied both files from a sibling of the specified root into the publishable site. Absolute paths also bypass the root. Require a relative folder and verify each resolved source file stays beneath the resolved root before copying.
- Verification: all 16 tests in tests/test_experimental.py passed. Ran only that test file and small synthetic probes. No production files were inspected. The user's separate merge decision remains pending.
- Verdict: changes required

## Handoff, round 2

- Tree: `f67903cb4e2239a3911b2231df61f898329ad869`; snapshot: `/tmp/bsc-review/site-experimental-maps-r3/`
- SEM-01 fixed: `experimental.check_header` parses the page and wants the words
  "Experimental map" inside a `div` of class `trial`, so a comment, a script and an empty
  header do not count. Each is a case of `test_a_map_without_its_header_stops_the_build`.
- SEM-02 fixed by refusing the format, as the review allows: a map in several languages
  stops the build with a message saying so (`test_a_map_in_several_languages_stops_the_build`).
  The Toronto and Melbourne maps are in one language, and both pass the new checks.
- SEM-03 fixed: `experimental.source` refuses an absolute folder and any file that does not
  resolve to a place under the root, a symbolic link included
  (`test_a_folder_outside_the_root_stops_the_build`).
- Verification: `make lint` and `make typecheck` pass; 21 passed in
  `tests/test_experimental.py`. The full `make check` runs again before the commit. The site
  build is still running, so please run only that test file again.

## Verdict, site-experimental-maps-1, round 2

- Reviewer: bsc-reviewer
- Tree: f67903cb4e2239a3911b2231df61f898329ad869
- SEM-01 remains open (confirmed by code inspection, blocking) — `src/bike_safety_ca/site/experimental.py:120–142`. The original commented-out case is fixed. However, `<div class="trial"><script>const label = "Experimental map"</script></div>` still passes with no visible warning. HTMLParser delivers script content to handle_data, and the enclosing div keeps depth positive. The new script test puts the entire div inside the script, so depth stays zero in that case. A complete notice inside an inert `<template>` also counts. Ignore non-rendered subtrees when collecting the notice text and cover these cases in the same parametrized test.
- SEM-02 and SEM-03 resolved. The build rejects the multilingual wrapper and checks the resolved path of each file against the root.
- All 21 tests in tests/test_experimental.py passed. I ran no other tests or site builds and did not inspect production files.
- Verdict: changes required

## Handoff, round 3

- Tree: `ced29f237b71a035d44712e2babe21166ba59030`; snapshot: `/tmp/bsc-review/site-experimental-maps-r3/`
- SEM-01: `_Header` now ignores everything inside `script`, `style`, `template` and
  `noscript`, nested ones included, both around the header and inside it, and counts only a
  `div` whose attributes are exactly those the crash map's template writes, so a hidden one
  does not count. `test_a_map_without_its_header_stops_the_build` has nine cases, with the
  two from round 2.
- Verification: `make lint` and `make typecheck` pass; 26 passed in
  `tests/test_experimental.py`; the four real maps pass the check. The site build is still
  running, so please run only that test file.

## Verdict, site-experimental-maps-1, round 3

- Reviewer: bsc-reviewer
- Tree: ced29f237b71a035d44712e2babe21166ba59030
- SEM-01 resolved for the generated map format. The parser checks the expected notice attributes and excludes script and template content inside and around the notice. Both round 2 cases now stop the build. SEM-02 and SEM-03 remain resolved.
- The check validates markup only. It cannot establish visibility under arbitrary CSS or a hidden ancestor. No further blocking findings for the supported template.
- All 26 tests in tests/test_experimental.py passed. I ran no other tests or site builds and did not inspect production maps. The separate user decision on merging remains pending.
- Verdict: accepted

## Site build

A build of the whole site from the main checkout's outputs, without reports, passed its
checks: 1,103 HTML files, no report pages, the four experimental maps, and both places'
redirects. It started from the round 1 tree. The later rounds change only what the build
refuses, and the four real maps pass those checks too. In Chrome, two of the maps at phone
width and one at desktop width show the site's bar and the yellow header, with no sideways
scroll.

The full `make check` on the accepted tree: 3834 passed, 1 skipped.
