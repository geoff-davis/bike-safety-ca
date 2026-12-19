# Review: city-sections

## Current state

- Status: ready for reviewer
- Next action: reviewer reviews round 1
- Base commit: `1b0172c164343c1e6d39e2c9d1d608f9a46fbe5b`; snapshot: `/tmp/bsc-review/city-sections-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `city-sections-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-city-sections`. Another agent shares the name `bsc-implementer-3`: reply to pane `wF:p9`.
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-19T22:56:01Z`

## Handoff, round 1

- Tree: `95a07eb98a9b9eb88af1a148e880a296405a351f`
- Tier: Small
- Intended behavior and acceptance criteria (Geoff's request, 2026-12-19), all on the
  city page (`src/bike_safety_ca/site/build.py`):
  - (a) The stand-out section ("More crashes than similar intersections") opens with its
    one-sentence finding (`listed_finding`, `<p class="finding">`) as its headline, ahead
    of the definition sentence. The CSS makes that line 18px semibold.
  - (e) The stand-out section is now its own top-level section, `<h2 id="unusual">` (with
    a new "unusual" icon and the `UNUSUAL_HINT` title), and has an entry in the page's
    list of sections (`nav#sections`), after "Risky intersections", only where the
    section is drawn (`_unusual` non-empty: a ranking with a stand-out test). The risky
    intersections section now ends with its own "Back to the list of sections" link, and
    the stand-out section gets one too. Anchors `#unusual` and `#watching` keep their
    ids (city_report links to `#watching`).
  - (b) "Streets to study" is an `<h3 id="streets">` right after the stand-out table, its
    "Show more" fold and the table's notes and caveat, before "Changed, still watching".
    Under it: one line with the fitted / recorded / neutral wording variants kept, the
    streets as an `<ol class="streets">`, then the map link (only where the map draws
    them, as before).
  - (c) The crash-type line is under `<h3 id="kinds">Intersections where one kind of
    crash is unusually common</h3>` (the heading the city report uses), right after the
    streets. Heading and line are omitted where the city has none; the same for streets.
  - "Changed, still watching" now follows the streets and kinds, so its intro names the
    list it refers to ("met the test for more crashes than similar intersections ... left
    out of that list") in place of "this test" / "the list above".
  - Without a stand-out test (`unusual` is None), `_unusual` returns "" and the streets
    and kinds stay at the end of the risky-intersections section, as before; with no
    ranked corners they stay under `<h2 id="map-views">On the crash map</h2>`.
- Changed areas and affected producers and consumers: `_unusual`, `_other_views`,
  `_watching` intro, the city page's nav and model section in `city_page`,
  `ICONS_BY_SECTION`, `_hint`, `style.css` (`p.finding`, `ol.streets`). Nothing else
  calls `_unusual` / `_other_views` but `tests/test_changed_marks.py` (calls `_unusual`
  directly, still passes).
- Pattern inventory: every test that located the section by `<h3 id="unusual"` now uses
  `<h2 id="unusual"` (test_city_fold, test_school_kept, test_corner_states,
  test_few_crashes, test_site); the two "left out of the list above" assertions and the
  street wording assertions updated to the new text.
- Verification:
  - `make check` | staged tree | pass, 2308 passed | none | bsc-implementer-3
  - Full site built from the main checkout with this code
    (`output/site_city-sections_2026-12-19`, served on :8012) | pass
  - Browser (headless Chrome, full-page screenshots cropped to the sections), Los Altos
    and Berkeley, before (live build `site_main_2026-12-19-0a96cbe`) and after, at
    1280 px and 390 px: the nav shows the new "More crashes than similar intersections"
    entry (wraps as its own pill at 390 px); the risky section ends with its back link
    (shown at phone width only, as CSS has it); the stand-out h2 opens with the bold
    finding line, then the definition, table, fold, notes, caveat; then "Streets to
    study" with the three streets numbered and the map link; Berkeley then shows the
    kinds heading and line (Los Altos has no kinds, so neither appears); then "Changed,
    still watching". At 390 px the stacked table rows are unchanged. Print preview and
    shared-link opening concern the crash map page, which this change does not touch.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Stand-out test present: h2 section, nav entry, order finding < def < table < fold < caveat < streets < kinds < watching < back link | `test_the_stand_out_corners_are_a_section_with_their_finding_first` | caught | new |
  | No stand-out test: no nav entry, streets inside model section | `test_without_a_stand_out_test_the_streets_stay_with_the_risky_corners` | caught | new |
  | No ranked corners: streets under map-views h2 | `test_a_city_with_no_ranked_corner_still_points_to_its_streets` | caught | updated |
  | Street wording variants | `test_a_streets_list_partly_on_recorded_crashes_does_not_credit_the_model` | caught | updated |
  | Neither streets nor kinds: no headings | `test_the_crash_map_s_other_views_are_pointed_to_where_the_city_has_them` | caught | existing |

- Settled decisions (do not re-report): streets come before "Changed, still watching"
  (Geoff's request), so the watched corners no longer sit right under the list they are
  left out of; their intro names that list. The streets and kinds sit inside the
  stand-out h2 as h3s, as they sat inside the risky h2 before. The nav label is the
  full name `ranking.UNUSUAL` (one name everywhere, #132).
- Known limitations and out of scope: no wording change to the finding sentence itself.

## Verdict, city-sections-1, round 1

- Tree: 95a07eb98a9b9eb88af1a148e880a296405a351f
- No blocking findings. The staged diff passed the reverse check. All 238 tests in test_city_fold, test_corner_states, test_few_crashes, test_school_kept, test_site and test_changed_marks passed.
- I built eight synthetic city pages covering every combination of stand-out test, streets and crash kinds. All section links had exactly one target, the optional headings and navigation matched the available content, and street names were escaped. I relied on the handoff for the full-site browser checks.
- Verdict: accepted
