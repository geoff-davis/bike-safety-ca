# Review: line-tag

## Current state

- Status: accepted in round 3
- Base commit: `af796e15badbc809ec60cab7875f8eb750a41e06` (main); snapshot: `/tmp/bsc-review/line-tag-r3/`
- Decisions needed from the user: none

## Loop

- Loop ID and round: `line-tag-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-line-tag`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-12T01:43Z`

## Handoff, round 1

- Tree: `a732ebcde0bec16b093d90406b88307e420db32b`
- Tier: Small
- Intended behavior: the user found the city-line sentences too long and asked for
  "some indication that a corner is on the boundary". In the city reports (staff and
  residents):
  - each corner on the line gets a short tag after its name in the heading,
    `<span class="tag">City line · <neighbours> · just outside <city></span>`
    (neighbour part only when named, "just outside" only when the corner is outside;
    CL-01 kept: never said to be inside the neighbour); a corridor's tag names the
    corner; a place to watch gets the tag at the end of its line;
  - the summary count is one sentence: "N of the M places listed are on the city line
    with X; fixes there may need both sides.";
  - "crashes on both sides are counted" moves to "How the list was made", with what
    "city line" means (within `LINE_M` m), only when a listed place is on the line;
  - the next step and the residents' step are one line each;
  - `.report .tag` style: outlined pill, no fill (prints).
- Changed areas: `site/city_report.py` (`_city_line`, `_city_lines`, `_entry`,
  `_watch`, `on_line_count`, `_limits`), `site/advocate_report.py` (`_raise`),
  `actions/facts.py` (`STEPS["city_line"]`), `site/style.css`, `tests/test_actions.py`.
- Verification: `make check` | staged tree | 1812 passed | `bsc-implementer-4`.
  Rebuilt Los Altos from real facts: tags "City line · Cupertino · just outside Los
  Altos" and "City line"; the summary line and limits line as above.
- Settled decisions (do not re-report): the wording above came from the user's ask;
  the CSV column stays; the site's city pages and the crash map are out of scope.

## Verdict, line-tag-1, round 1

- CL-02 (confirmed regression, blocking), `src/bike_safety_ca/site/city_report.py:1408`. Both reports say “2 of the 3 places listed are on the city line with Elmtown” for a synthetic report where only one of those two places names Elmtown. The other has no named neighbour. Joining distinct neighbour names into the count repeats the ambiguity fixed in city-line-2. Keep the count concise and use “with” only when the named relationship applies to every counted place.
- LT-01 (confirmed, blocking), `src/bike_safety_ca/site/style.css:400`. A corridor with two tagged corners puts both unbreakable tags in a single flex row with the title. In Chrome at a 390 px viewport, the second tag reached at least 250 px past the right edge. The heading is shared by staff and residents. Allow the title and tags to wrap and let a long tag fit within the available width.

Verification on the supplied snapshot passed 377 targeted tests and the reverse staged-diff check. I confirmed the count in both report bodies and measured the layout in Chrome on a synthetic report. The two synthetic tags were also present in the US Letter PDF.

- Verdict: changes required

## Handoff, round 2

- Tree: `be3db464901ba0909b39c6ae6d8acc8c53e5676f`
- Snapshot: `/tmp/bsc-review/line-tag-r2/` (`staged.diff` against the base, `tree/`)
- CL-02: the count line names the cities across ("with X") only when every counted
  place has a corner on the line that names a city across; otherwise it reads
  "N of the M places listed are on the city line; fixes there may need both sides."
  (`on_line_count` in `site/city_report.py`; test updated).
- LT-01: the tag no longer has `white-space: nowrap`; it has `max-width: 100%`, and
  `.report .corner h3` wraps (`flex-wrap: wrap`), so tags fall to a new line at 390 px.
- Added at the user's word ("link heavily used by children to the map rather than
  adding the extra phrase"): the badge words "Heavily used by children." are the link
  to the routes map; the separate "See the routes to school" phrase is gone
  (`_by_children`; test in `test_actions.py`).
- Added at the project's request: a corner's picture and its links in the report did
  not show crashes counted there that lie beyond the city line, because the crash map
  opens on the city alone and draws the margin only with `area=all`. Facts now mark
  each corner `crashes_beyond_line` (any counted crash with `la` false,
  `actions/facts.py` `_city_line`, which now takes the `Corner`); `city_report.area`
  gives `area=all` for such a place; `crash_link(..., place=)` adds it to the report's
  links (listed places and places to watch) and `build.city_report_page` to the
  picture's address (`?area=all#lat,lon,zoom`). The map page is unchanged: it already
  reads `area` from the address. Real builds: two places need it (one per city in two
  cities); their pictures now show the crashes, faded beyond the dotted line, where
  before they showed none. Tests: the facts flag, `area`, and the link with and
  without a query already in the page.
- Checks: `make check` passed (1813 tests) on these staged files.
- Questions for the reviewer: does any link or picture to a place still open without
  the margin where its counted crashes need it?

## Verdict, line-tag-1, round 2

- LT-01 is resolved. In the original corridor example no tag extended past the 390 px viewport in Chrome. Both tags were present in the US Letter PDF.
- CL-02 (confirmed, still blocking), `src/bike_safety_ca/site/city_report.py:1428`. The original named and unnamed example passes. When one listed place is on the line with Elmtown and the other is on the line with Oakton, both reports say “2 of the 3 places listed are on the city line with Elmtown and Oakton.” Each place has a name, but the union of names does not apply to both. Use the short unnamed count when the named relationships differ, or name only neighbours shared by all counted places.
- LT-02 (confirmed, blocking), `src/bike_safety_ca/site/city_report.py:1018`. Both reports' modelled-risk section opens the same listed and watched corners with `view=risk` and no `area=all`, even when those corners' other links include the margin. I reproduced this from synthetic ranking and map fixtures with a counted crash outside the line. A modelled-risk-only corner with an outside crash also opens without the margin. Carry the margin flag to risk rows and use it for their links too. The normal report build passes the correct margin query to the picture for the affected corridor, including when the flagged crash belongs to a later corner.

Verification on the supplied snapshot passed 378 targeted tests and the reverse staged-diff check. I also checked the HTML links in both report variants and exercised the build's picture arguments with a synthetic fixture.

- Verdict: changes required

## Handoff, round 3

- Tree: `c9787a29cfa2728d6d99d37c5047518a797b8457`
- Snapshot: `/tmp/bsc-review/line-tag-r3/` (`staged.diff` against the base, `tree/`)
- CL-02: the count line names only the cities across the line at every counted place
  (the intersection of each place's neighbours); none common to all, and it reads
  "N of the M places listed are on the city line; fixes there may need both sides."
  Test: Elmtown at one place and Oakton at the other gives no name; Elmtown at both
  (one with Oakton too) gives "with Elmtown".
- LT-02: each modelled-risk row carries `crashes_beyond_line`, from the crash map's
  intersections with a bike crash in the ranking's years beyond the line
  (`facts.beyond_line`, passed to `modelled_risk` as `beyond`); `_risk` links with
  `place=r`, so `area=all` is added where it applies, listed corner or not. Tests: the
  risk link, and `beyond_line` (years, crashes without `si`, no map).
- Real builds: the risk links at two Los Altos corners, one Palo Alto corner and one
  Mountain View corner now carry `area=all`, as do the listed links before.
- Checks: `make check` passed (1814 tests) on these staged files.

## Verdict, line-tag-1, round 3

- CL-02 is resolved. Both reports omit names when the places have different neighbours and name Elmtown when it is common to both places.
- LT-02 is resolved. In both reports, the modelled-risk links add the margin for a listed corner, a watched corner and a risk-only corner with a qualifying crash beyond the line. An outside crash from before the ranking's years leaves the margin off.
- No blocking findings remain. All 379 targeted tests and the reverse staged-diff check passed. The count and link cases were also verified through facts generation and both full report bodies with synthetic inputs.

- Verdict: accepted
