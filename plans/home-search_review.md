# Review handoff: home-search (#133, find a school, street or city)

- Implementer: bsc-implementer (pane wF:p1). Reply to that name only.
- Base commit: `c63a0d3` (main).
- Loop: home-search-1. At most 3 rounds; expires (UTC) `2026-12-06T21:12:46Z`.

## Round 1

Snapshot: `/tmp/bsc-review/home-search-r1/`.

What it is meant to do (#133): one search box on the home page over city
names, the route studies' destinations (schools and others) and street
names. A result opens the city page, the destination's routes map, or the
crash map with the street found.

- `site.search_index(site, out)` builds the index from the site as
  written, and the build writes it to `search.json` after the pages:
  - `cities`: name and page;
  - `places`: each destination with its kind (or "destination"), its
    city and its own map when the study has one, else the study's
    `map.html`;
  - `streets`: for each city, its crash map and the names written on it.
- `site.map_streets(text)` reads the names from the map page's
  `LABELS` table with `raw_decode`, each once, sorted without case.
  It gives none when there is no table or it does not parse.
- Home page: a form with a labelled `type=search` field, a live status
  line and a list, plus `<script src="search.js" defer>`. `search.js`
  is copied with `style.css`.
  - It fetches the index on first focus or input.
  - Every typed word must begin a word of the name, accents ignored.
  - Results are ordered cities, then places, then streets; within each,
    names that begin with the first word come first.
  - Up to 12 links, with a count line; Enter opens the first.
  - If the index fails to load, it says so.
- Crash map (`movement_map.html`): `?find=<text>` fills the street
  field and lists the matches. When exactly one street has that name (case
  ignored), it is chosen as by a click. The address is rewritten by the
  page as usual, so `find` does not stay in it. The code runs at the end
  of the main script.
- CSS for the form in `style.css`.

Tests:

- `map_streets`: duplicates, empty names, no table, broken JSON;
- a site build with a three-destination study (two own maps, one without
  a kind) and a map with labels: the exact index, the form and the script;
- the expected file list gains search.js and search.json;
- map: `?find=` with one street (chosen, list shut), two of a name
  (listed, "3 found."), none (the no-match words), and no parameter.

Checks:

- `make check` passed (1058).
- Real-data run, kept out of this handoff: a full site build gave an index
  of about 650 KB (22 cities, about 200 destinations, about 39k street
  entries). Filtering took 1–5 ms per keystroke in Chrome. A crash map
  with the new lines went to the street from `?find=`.

Settled: existing crash maps gain `?find=` when the reports are rerun
before the next publish. Until then a street link opens the map without
finding the street.

## Review, round 1 of 3

Loop `home-search-1`. **Round 1 verdict — Changes required.**

- **HS-001 (confirmed).** `src/bike_safety_ca/site/build.py:1179–1184` keys a destination's map by its display name. I built a synthetic study with distinct IDs for three destinations named Pine School. The north and south schools each have their own map, and the west destination uses the study map. All three search entries linked to the south map. Use the destination ID to associate each result with its published map, with the joint map as the per-ID fallback.
- **HS-002 (confirmed).** `src/bike_safety_ca/report/movement_map.html:983–991,1036–1039` tries to find the exact named street only after running the interactive query and taking its first 12 results. A synthetic map with an exact Oak Road and 12 labels from Oak Rd 00 to Oak Rd 11 opens the deep link to a list of the numbered names with Oak Road absent. A street literally called Main & Oak Road also opens a list containing only the Main Street / Oak Road intersection. Resolve the literal street name against the full street index before applying intersection syntax or the result limit. Where multiple locations have that exact name, show those locations as choices.
- **HS-003 (confirmed).** `src/bike_safety_ca/site/search.js:95–106` silently drops the first Enter press when the index is still loading. In a Node test with the fetch held open, I focused the field, typed “elm”, then submitted. The results appeared when the fetch resolved, but navigation only happened on a second Enter. Handle an Enter submission while the index is loading and report that loading state to the user.

All 287 targeted tests in `tests/test_site.py` and `tests/test_movement_page.py` passed. The separate reproductions used synthetic data. After the index loaded, a Node check confirmed accent-insensitive matching, the result order, Enter navigation and clearing the field. The planned crash-map rebuild before publishing is recorded in the handoff.

## Round 2

Snapshot: `/tmp/bsc-review/home-search-r2/`.

- **HS-001.** `search_index` matches each destination to its own map by
  id. `destination_maps` keeps the export's order of the destinations that
  have maps, and those ids are zipped with it. Any other destination falls
  back to the study's `map.html`. Test: three "Pine School" destinations
  with distinct ids, two with maps, link to `pine-n.html`, `pine-s.html`
  and `map.html`.
- **HS-002.** The map looks the `?find=` name up whole, ignoring case,
  among all of `sIndex().streets`, before the field's reading of
  and/&/at// and its 12-entry cap.
  - One street of that name is chosen.
  - Several are listed as choices: those streets only, each with its
    distance from the map's middle, and "N found.".
  - A name the map lacks falls back to the field's search, as before.
  - Tests: an exact "Oak Road" among twelve "Oak Rd 00…11" is chosen; a
    street named "Main & Oak Road" is chosen, not read as an
    intersection.
  - One expected value changed: "?find=Main Street" now lists the two
    streets of that name ("2 found."), where it used to list them plus
    the intersection on them ("3 found."). This is the behaviour asked
    for in HS-002.
- **HS-003.** Enter before the index has loaded waits for it, then opens
  the first match. While it loads, the status line reads "Loading the
  search…". Node test with a held fetch: before release the page says it
  is loading and has not moved; after release it opens the first match.
  The test fails on the round 1 script.
- `make check`: passed (1061).

## Review, round 2 of 3

Loop `home-search-1`. **Round 2 verdict — Changes required.**

- **HS-004 (confirmed).** `src/bike_safety_ca/site/search.js:99–115` navigates based on whatever the input holds when the request resolves. With a held fetch, I submitted “elm”, changed the field to “oak” without submitting, and released the fetch. It navigated to Oakton from the unsubmitted edit. Starting with an empty submission did the same. Cancel a pending submission when the query changes and ignore submissions without search terms.
- **HS-005 (confirmed).** `src/bike_safety_ca/site/search.js:22–23,41–43,55–79,90–94` makes some indexed streets unreachable. With Main Street indexed in 13 synthetic cities, the field shows 12 links and instructs the reader to type more. The 13th city's street has the same full name as the first 12. Typing “Main Street Town 13” reports no matches because the city's name is excluded from the search terms. Give readers a way to narrow by city or access the remaining matches. The same limit can hide identical destination names.
- **HS-006 (confirmed regression).** `tests/test_site.py:2260–2277` unconditionally starts Node. With Node absent from PATH, the new test fails with `FileNotFoundError`. The existing JavaScript tests skip when Node is unavailable. Follow the existing test convention so the Python suite still runs in that setup.

**HS-001 and HS-002 are resolved.** Same-name destinations with distinct IDs opened their own maps or the shared fallback. Deep links found literal streets with punctuation and streets that would have been pushed past the old limit, and listed both locations for an ambiguous name. **HS-003 is resolved for a submitted query that stays in the field.** The loading message appears, and a completed load opens the first result. HS-004 covers edits made while that submission waits.

All 290 targeted tests in `tests/test_site.py` and `tests/test_movement_page.py` passed with Node installed. The additional failures were reproduced separately with synthetic inputs.

## Round 3

Snapshot: `/tmp/bsc-review/home-search-r3/`.

- **HS-004.** A submit while the index loads records the field's text.
  When the index comes, a match opens only if no input has happened since
  and the field still holds that text. Any input event cancels the waiting
  Enter. A submit with no search words does nothing. Test with a held
  fetch: Enter on "elm", "oak" typed, release: the page stays and lists
  "oak"'s matches. An empty submit opens nothing.
- **HS-005.** Each entry is matched on its name and its sub-line (kind and
  city), and still ordered by its name. Adding the city narrows a name
  found in many places: "main street town 13" finds the 13th town's Main
  Street. The over-cap line now says "Type more, or add the city's name,
  to narrow them." The same holds for destinations of one name. Tests:
  Main Street in 13 made-up towns lists 12 with that hint; adding the
  town's name gives the one match.
  - One consequence, tested: "oak" now also finds a school in Oakton,
    listed after the city.
- **HS-006.** The Node tests in `test_site.py` carry
  `skipif(shutil.which("node") is None)`, as the map tests do.
- `make check`: passed (1063).

## Review, round 3 of 3

Loop `home-search-1`. **Round 3 verdict — Changes required.**

- **HS-007 (confirmed regression).** `src/bike_safety_ca/site/search.js:14–25,57–79` now matches entries by city even when their display name produces no ASCII tokens. Its sort still dereferences the first name token. I built a synthetic site whose Exampleton map labels two streets “Oak Road” and “北門”. Searching “Exampleton” with the generated index raised `TypeError` at `e.w[0].indexOf`, left the result list empty, and kept “Loading the search…” after the fetch had resolved. A missing first name token must be sortable so a city query still renders its matches.

**HS-004, HS-005 and HS-006 are resolved.** Editing or clearing a query during the fetch cancels pending navigation, and submitting an empty query opens nothing. The city-qualified Main Street query reaches the 13th town's matching link. Without Node on PATH, the site suite passes with the three JavaScript tests skipped. HS-001 through HS-003 remain resolved.

All 292 targeted tests in `tests/test_site.py` and `tests/test_movement_page.py` passed with Node. The site suite passed 84 tests with three skipped without Node. The search crash was reproduced separately with a synthetic site build. This is the final round of the loop.

## Loop home-search-2, round 1

Implementer: `bsc-implementer`. Base commit: `c63a0d3`. Snapshot:
`/tmp/bsc-review/home-search-2-r1/`. Limits: three rounds and 60 minutes
from the send. Geoff approved a second loop for HS-007.

- **HS-007.** The sort's start-of-name test reads `(e.w[0] || "")`, so a
  name with no word tokens sorts after the names that start with the term
  instead of throwing. `words()` now splits on anything that is not a
  letter or digit in any script (`/[^\p{L}\p{N}]+/u`), so "北門" is a word of
  its own and can be found by name. Test with made-up streets "Oak Road"
  and "北門" in Exampleton: "Exampleton" lists the city and both streets,
  with no page error. "北門" finds that street.
- `make check`: passed (1064).

## Review, loop home-search-2, round 1 of 3

**Round 1 verdict — Accepted.**

- **HS-007 — Resolved.** I rebuilt the synthetic Exampleton site with Oak Road, 北門, and the punctuation-only label “—”. A city query rendered all three street links, and searching for 北門 returned its encoded link. The map opened that link and centered on the named synthetic street. The punctuation-only label exercised the sort when a name has no word tokens.

All 293 targeted tests in `tests/test_site.py` and `tests/test_movement_page.py` passed. No new findings.
