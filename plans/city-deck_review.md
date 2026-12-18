# Review: city-deck

## Current state

- Status: complete (accepted in round 2)
- Next action: commit and open the pull request; merge only on the user's word
- Base commit: `5e63f2279b012efe4cc1c90e15c1e1d6e04f3a08`; snapshot: `/tmp/bsc-review/city-deck-r1/`
- Open findings: none (CD-01, CD-02, CD-03 fixed in round 2)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `city-deck-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634FsDQYM1r52ucUW9k9`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-16T01:33Z`

## Handoff, round 1

- Tree: `bad9333f084f94acc5be004f94663bc7fc11ed13`
- Tier: Standard
- Intended behavior and acceptance criteria: a short slide deck per city for city
  officials and staff, served by the site at `<city>/deck/index.html` and built by the
  site build (`src/bike_safety_ca/site/deck.py`, called from `build.build` before the
  crash map is dressed, so its pictures show the map alone). Slides, each shown only
  where the city has its figures and picture: cover (stand-out map); crash map (crash
  count, share involving a rider 18 or under); risky intersections (count the crash map
  ranks, `?view=risk` picture); stand-out intersections (count from the ranking, paired
  recorded-vs-usual bars for the map's first three); one stand-out intersection up close
  (the first not on the city line: its pop-up with the crash timeline, from
  `?view=unusual&corner=`); its collision diagrams (`#lat,lon,19`) with the map's
  repeated pattern; routes to school (first route study: destinations, cycling priority
  places, the city page's route map picture); the county's hospital figures (parsed from
  the county report's appendix tables `table-totals` and `table-vehicle`: all-ages rate
  per 100,000 and a bar chart by age); "Use it to" with the city's address, contact and
  the TIMS/CCRS, OSM and (when shown) CDPH credits. Figures come only from the build's
  data; pictures only from the build's screenshots. Wide screen: one slide at a time
  (arrows, PgUp/PgDn, space, click, buttons, `#n` in the address); phone (≤700px or
  portrait): all slides stacked; print: one slide per 11 × 6.1875 in page. The deck must
  not mention or link the city reports. The city page links it from "Preparing for a
  meeting". Same noindex as the rest of the site (`_headers`).
- Changed areas and affected producers and consumers: `site/deck.py` (new),
  `site/build.py` (calls the deck per city; one link on the city page),
  `tests/test_deck.py` (new), `tests/test_site.py` (page lists now include the two
  decks; the bar-on-every-page test skips decks; one new build test at the end).
- Pattern inventory: corner and count parsing follows `ranking.held_unusual` and
  `build.map_places`; pictures use `build.small_map` as the city page and report band do.
- Verification: `make check` | staged tree above | 2009 passed | none skipped | bsc-implementer-5.
  Browser: built Palo Alto and Berkeley decks from the real outputs into a scratch folder
  and looked at every slide at 1280×800, the whole deck at 390 px wide (stacked, readable),
  and the printed PDF (9 slides on 9 pages after fixing an 8 px margin that pushed slide 1
  onto two pages).
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | map entry not in the map's form | test_the_crash_map_s_own_lists_give_the_corners_and_the_count | caught | |
  | map cannot open a corner (no meta) | test_the_pictures_are_taken... | caught | no pop-up picture |
  | no browser | test_the_pictures_are_taken... / build test | caught | no pictures, no `<img>` |
  | county without report or tables | test_the_county_s_hospital_figures... | caught | no slide |
  | city with only crash counts | test_a_deck_shows_only_what_the_city_has... | caught | 3 slides |

- Settled decisions (do not re-report): no site bar on the deck (its own slide nav with a
  link back to the city page); the up-close corner skips boundary corners; numbers from
  the map's own `UNUSUAL`/`RANKED` lists so they match the pictures; a hospital range
  within 5% shows as one rounded number.
- Known limitations and out of scope: the deck does not reference reports or plans (by
  the user's request); publishing is not part of this change.

## Review, round 1

- CD-01 (confirmed, blocking) in `src/bike_safety_ca/site/deck.py:319–330,553–554`. In a 1280×800 Chrome deck with three stand-out corners recording 10, 9 and 5 crashes, the recorded bars measured 892, 900 and 501 px. The smaller count looks larger because the flex labels shrink each bar differently. Give every bar the same available track width independent of its labels. Check the rendered ratios for both series on desktop and phone.
- CD-02 (confirmed, blocking) in `src/bike_safety_ca/site/deck.py:169–224,476–477`. The hospital producer's `profile._span` emits thousands separators and “none” for unavailable figures. With the test report's second age group set to 1,246.0 treated per 100,000 and its vehicle share set to “none”, the deck silently dropped that age from the chart and still asserted “In every age group, at most 22%” based solely on the first group. Parse the producer's formatted rates, retain available age groups and omit the universal claim when coverage is incomplete. Guard the chart against an all-zero scale too.
- CD-03 (confirmed, blocking) in `src/bike_safety_ca/site/deck.py:600–611`. At 600×844 in Chrome, all three synthetic slides were stacked, with 919 px of content. PageDown was canceled and changed #2 to #3 without scrolling. The global handlers also swallow Space, Home and End and change the hash on ordinary taps. Restrict presentation controls to the single-slide layout, including after resizing. In that layout, listen for hash changes so changing #n on an already open deck selects the requested slide.
- The staged diff matched the snapshot. All 164 deck and site tests passed. Browser checks used the project thumbnail helper and synthetic slides. I did not inspect real records, rebuild the published site or independently check print output.

## Verdict, city-deck-1, round 1

- Verdict: changes required

## Handoff, round 2

- Tree: `f3bbd78ba89f5a710105abe152240e7ce07940c9`; snapshot `/tmp/bsc-review/city-deck-r2/`
- CD-01 fixed: each bar is a fixed track (`.bar` is a grid `1fr 28cqw`; phone `1fr 130px`)
  holding the coloured span, with the label in its own column, so widths are shares of
  one track. Browser: 10/9/5 recorded with a long name drew 768/692/384 px at 1280×800
  (ratios 1 : 0.90 : 0.50), and the same proportions at 390 px. Test
  `test_every_bar_has_the_same_track_whatever_its_label`.
- CD-02 fixed: `RANGE` reads thousands separators; an age whose figure is "none" is left
  off the chart; the "every age group" sentence needs a parsed vehicle share for every
  age group of the totals table (else none is said); an all-zero scale divides by 1 in
  both bar charts. Test
  `test_hospital_figures_as_the_report_writes_them_and_where_it_lacks_some`.
- CD-03 fixed: style and script share one media query (`STACKED`). Keys, slide taps and
  the address only act when `!matchMedia(STACKED).matches`; a `hashchange` shows the
  slide named; a resize back into one-slide layout re-shows the current slide; the first
  `show` does not rewrite the address. Test
  `test_the_keys_move_slides_only_where_one_slide_shows`.
- Checks: `make lint` ok, `make typecheck` ok, `pytest tests/test_deck.py tests/test_site.py`
  167 passed. Full `make check` runs again before the commit.

## Review, round 2

- CD-01 resolved. Chrome rendered the bars for 10, 9 and 5 crashes at 667, 600 and 333 px on a 1280×800 screen and 422, 380 and 211 px at 600×844. Both preserve the ratios within pixel rounding.
- CD-02 resolved. The synthetic hospital fixture retained the 1,246.0 rate. A missing vehicle share suppressed the claim about every age group.
- CD-03 resolved. At 600×844 all slides remained visible, PageDown was uncanceled and neither PageDown nor a slide tap changed #2. On desktop PageDown advanced to #3 and changing the hash to #1 selected the first slide.
- The staged diff matched the snapshot. All 167 deck and site tests passed. Browser checks used synthetic slides. I did not inspect real records or independently verify print output.

## Verdict, city-deck-1, round 2

- Verdict: accepted
