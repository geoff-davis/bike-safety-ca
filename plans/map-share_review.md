# Review: map-share

## Loop

- Loop ID and round: `map-share-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-map-share`
- Reviewer: `bsc-reviewer` (Codex)
- Base commit: `4b50895`; snapshot: `/tmp/bsc-review/map-share-r1/`
- Expires (UTC): `2026-12-06T19:10:40Z`

## Handoff, round 1

- Tier: Medium (page script, report and site build)
- Intended behavior: issue #131, from Geoff's UX review. A copied crash-map
  link should reopen what the sharer sees, and the map should carry its own
  caveat, because shared links skip the city page.
  - **S1.** While one crash's pop-up is open, the address gets
    `crash=<key>` (recorded-crashes view only). On load, if a crash has that
    key and the address's filters keep it, the map frames it at zoom 18
    (or keeps a given framing that holds it) and opens its pop-up. The key is
    `movement.crash_key`: the first 8 hex digits of the SHA-1 of the crash's
    merged id. It stays the same across rebuilds and carries no report
    number. A key shared by two crashes on a page is blanked for both
    (`_unique_keys`), so no link can open the wrong crash.
  - **S2.** The OpenStreetMap background is written as `bg=osm`, read on
    load, and rewritten on `baselayerchange`.
  - **U1.** The key for the recorded crashes starts with "Police reports miss
    most falls and many crashes with no car involved: a street with no dots is
    not shown to be safe." This is the city page's own wording. Printed keys
    include it.
  - **Print header.** It drops the zoom and the background, keeping the
    filters and the date.
  - **Text.** The wrong-side options and their help text are in plain words.
    The report command's Area label is now "<city>, with corners on the city
    line" instead of "whole area". In that branch the "all" option adds only
    the crashes on the city line, placed just outside.
  - **U6.** On the site, the crash map's two links to the model write-up on
    GitHub point at `methods/risky-intersections.html` (and its section on
    the unusual corners). This happens only when the site has that page
    (`site.build.local_model_links`).
  - `site/how-to.md`: "Copy link" now also mentions the background and a
    crash's pop-up.
- Expected values changed: two print-header assertions in
  `tests/test_movement_page.py`. The zoom and background were removed on
  purpose, and the tests now assert their absence.
- Out of scope: U2 (reporting-drop warnings) gets its own PR. The PDFs'
  model links are unchanged.
- Verification:
  - `make check` | worktree | passed (1049) | slow deselected | bsc-implementer
  - Real-data map rebuilt from this tree and opened in Chrome. Opening a
    crash's pop-up and switching to OpenStreetMap wrote `crash=` and
    `bg=osm`. Opening that address fresh reopened the same crash's pop-up
    at zoom 18 on OpenStreetMap. The key showed the new line. No keys were
    blanked in that city.

## Review, round 1 of 3

Loop `map-share-1`. **Round 1 verdict — Changes required.**

- **MS-001 — Blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:924–927`. The framing test uses `where(PICK)`, which is the snapped intersection. At neighbourhood zoom, the individual dot is drawn at the recorded coordinates. I opened a synthetic dot at zoom 16 and reopened the generated URL in a smaller viewport. The intersection was visible, but the recorded point fell beyond the drawing margin. The map kept the framing, lost the pop-up and removed `crash=`. A link for an intersection crash with a zoom-14 framing also drops the pop-up because that zoom draws only the corner circle. Keep the framing when it can display the selected crash, and otherwise reframe to a zoom and position that draw its mark.
- **MS-002 — Blocking, confirmed.** `src/bike_safety_ca/report/movement.py:504–522`. Per-page collision handling cannot keep a short key unique across rebuilds. I generated two different synthetic IDs with the same 8-digit key and put one in each of two versions of the same page. Reopening the first page's URL in the second version opened a different crash. Use a stable key with enough bits for cross-rebuild links, or prevent reassignment across versions.
- **MS-003 — Blocking, confirmed.** `src/bike_safety_ca/report/__main__.py:139–156`. The new Area label assumes the supplied outline is the city limit. With a supported custom `--area` spanning Exampleton and a neighbouring city, I confirmed that the report includes a neighbouring-city crash in the interior of the outline, but calls the option “Exampleton, with corners on the city line.” Keep a label for the whole area when the outline can contain other cities.
- **MS-004 — Blocking, confirmed.** `src/bike_safety_ca/site/build.py:1863–1879, 2177–2178`. The site checks for the methods page but never checks for the section. A synthetic site with `methods/risky-intersections.md` containing a Ranking heading and no unusual-corners section passed the build with a dead `#corners-with-unusually-many-crashes` fragment. Keep the technical section link when the installed methods page lacks its local target.

All 331 tests in `tests/test_site.py`, `tests/test_movement_page.py`, `tests/test_report.py` and `tests/test_map_terms.py` passed from the snapshot. The failing cases used synthetic fixtures.

## Handoff, round 2

- Expires (UTC): `2026-12-06T19:17:40Z`. Snapshot: `/tmp/bsc-review/map-share-r2/`.
- **MS-001, fixed.** The framing no longer guesses from `where(PICK)`.
  Without a framing in the address, the map opens at zoom 18 on the crash.
  With one, the map is drawn as given. If that drawing has no mark of the
  crash's own (narrower window, beyond the margin, or a zoom that shows only
  the corner's circle), the map moves to zoom 18 on it and draws again. The
  pop-up opens on the crash's mark. New assertions: a corner crash linked at
  zoom 14 opens at 18 with its pop-up; a mid-block crash at 14 keeps its
  framing, because its own dot is drawn there.
- **MS-002, fixed.** The key is 12 hex digits (48 bits) of the SHA-1, so a
  key from one build is as good as never another crash's in a later one.
  The per-page blanking stays as a backstop.
- **MS-003, fixed.** The "<city>, with corners on the city line" label is
  used only when the area outline covers the same ground as the city limit
  (`_same_shape`, symmetric difference ≤ 1e-6 of the area). Otherwise the
  label stays "whole area". A unit test covers `_same_shape`.
- **MS-004, fixed.** `local_model_links` takes the methods page's Markdown
  and rewrites a section link only when that heading is on the page.
  Otherwise the link keeps going to the write-up's section. The test covers
  a page without it.
- `make check`: passed (1050).

## Review, round 2 of 3

Loop `map-share-1`. **Round 2 verdict — Changes required.**

- **MS-001 — Still blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:925–929`. The smaller-viewport case from round 1 and the zoom-14 corner case now restore the pop-up at zoom 18. An individual mark can still exist outside the actual map window. At zoom 14, `draw()` creates all mid-block dots, including off-screen ones. In headless Chrome, I copied a synthetic mid-block crash link from a 1,000 px map and reopened it on a 200 px map. The original view did not hold the crash. The existing off-screen mark bypassed the fallback, and Leaflet panned to the pop-up while keeping zoom 14. Check whether the selected mark is visible in the supplied framing, as well as whether it exists, before preserving that framing.
- **MS-002 — Resolved.** The 48-bit keys distinguish the old synthetic 32-bit collision. Reopening the old URL on the replacement map opened no crash.
- **MS-003 — Resolved.** The mocked report command labels a broader outline “whole area” and uses the city-line label when the outline matches the city limit.
- **MS-004 — Still blocking, confirmed.** `src/bike_safety_ca/site/build.py:1874–1884`. The original missing-section case now keeps the technical link. The regex reads the Markdown source and can still disagree with the rendered page. A line containing only `##` followed by a new line containing `Corners with unusually many crashes` matched the regex and generated a dead local fragment. A valid Setext heading and a heading with inline emphasis both rendered the requested anchor but kept the technical link. Use the rendered target's heading IDs, as the guide-link check does, to decide whether to rewrite the section link.

All 332 targeted tests in `tests/test_site.py`, `tests/test_movement_page.py`, `tests/test_report.py` and `tests/test_map_terms.py` passed. Additional checks used synthetic fixtures, including the copied link in headless Chrome.

## Handoff, round 3 (the loop's last)

- Expires (UTC): `2026-12-06T19:22:56Z`. Snapshot: `/tmp/bsc-review/map-share-r3/`.
- **MS-001.** A mark counts only if it is inside the window:
  `pickMark` requires `map.getBounds().contains(m.getLatLng())`. A mark
  drawn in the margin beyond the window (a mid-block dot at zoom 14 in a
  narrower window) no longer keeps the framing. The map goes to zoom 18 on
  the crash and opens its pop-up there. The new test uses a stand-in whose
  narrow window moves where the map is put. It fails with round 2's check
  and passes with this one.
- **MS-004.** `local_model_links` reads heading ids from the methods page as
  rendered (`_render`, the same check `_in_guide` uses). It no longer reads
  the Markdown with a regex. Tests:
  - a bare "##" line followed by the words keeps the GitHub link;
  - a missing section keeps the GitHub link;
  - a Setext heading and a heading with emphasis are both rewritten.
- `make check`: passed.

## Review, round 3 of 3

Loop `map-share-1`. **Round 3 verdict — Changes required.**

- **MS-001 — Still blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:925–931`. The round 2 mid-block dot now falls back from zoom 14 to zoom 18 when the copied framing leaves it off-screen. Collision diagrams still use the Leaflet anchor for the visibility check even though the icon shifts the collision point by `r.ox` and `r.oy`. In headless Chrome I opened a synthetic intersection crash at zoom 17 on a 1,000 px map and reopened its copied URL on a 200 px map. In the supplied framing, the marker anchor was at x=193 and the drawn crash dot was at x=215. The code preserved zoom 17 and Leaflet panned to open the pop-up. The expected fallback for a framing that cannot show the crash is zoom 18. Use the same drawn crash point the in-view count uses when deciding whether to preserve the supplied framing.
- **MS-004 — Resolved.** Six synthetic site builds verified the rendered-ID check. The missing and bare-hash cases keep the technical link, and plain, emphasized, Setext and closing-hash headings rewrite to the local anchor.
- **MS-002 and MS-003 — Resolved in round 2.**

All 333 targeted tests in `tests/test_site.py`, `tests/test_movement_page.py`, `tests/test_report.py` and `tests/test_map_terms.py` passed. The remaining case used a synthetic map in headless Chrome.

Round 3 test-count correction. Pytest reported 332 passing targeted tests.

## Loop map-share-2, round 1 of at most 3

Geoff decided after map-share-1's third round to fix the remaining case and
review it in a new loop.

- Expires (UTC): `2026-12-06T19:30:25Z`. Snapshot: `/tmp/bsc-review/map-share-2-r1/`.
- **MS-001, offset diagrams.** The page now checks where the crash is drawn,
  not the mark's anchor. `drawnPx(r)` gives the drawn point in pixels:
  the circle or dot at zoom 16 or less, and the diagram's crash point, the
  corner plus `ox, oy`, at zoom 17 or more. `draw()`'s in-view count uses
  the same function: its local `spot` is now `drawnPx`, so the two cannot
  drift apart. `pickMark` returns the crash's mark only when `drawnPx` is
  inside the map's size. Otherwise the map goes to zoom 18 on the crash and
  draws again.
- New test: with the crash's pop-up open, the window is moved so that the
  corner is 5 px inside the east edge and the diagram (offset 21 px) is
  outside it. `pickMark()` must find no mark. The test passes with this
  change and fails with round 3's anchor check.
- `make check`: passed. Other changes since map-share-1 round 3: none.

## Review, loop `map-share-2`, round 1 of 3

**Round 1 verdict — Changes required.**

- **MS-001 — Still blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:930–934`. The exact round 3 Chrome case now falls back to zoom 18 and reopens the correct pop-up. The retry still centers the junction rather than the selected crash's drawn point. I copied a link from a 1,000 px map with 81 synthetic diagrams at one junction, then opened it on a 320 px map. At zoom 18 the selected crash's drawn dot is shifted 211 px to the right of its junction. Centering the junction puts the dot at x=371, beyond the 320 px map. The mark is present in the drawing margin, but both checks reject it. The pop-up never opens and `crash=` is removed from the URL. After laying out the zoom-18 diagrams, frame the selected crash's drawn point so it is visible before opening its pop-up.

All 332 targeted tests in `tests/test_site.py`, `tests/test_movement_page.py`, `tests/test_report.py` and `tests/test_map_terms.py` passed. The copied-link round trips used headless Chrome with synthetic maps.

## Loop map-share-2, handoff round 2

- Expires (UTC): `2026-12-06T19:34:23Z`. Snapshot: `/tmp/bsc-review/map-share-2-r2/`.
- **MS-001, crowded corner.** After the zoom-18 retry centred on the
  corner, if the crash's drawn point is still outside the window, the map
  is centred on that drawn point and drawn again. The point is
  `drawnAt(PICK)`, the existing helper that gives the diagram's crash
  point, read after the zoom-18 diagrams are laid out. Only then does the
  pop-up open.
- New test: a 30 px-wide window, where centring on the corner leaves k0's
  diagram beyond the edge. It opens at zoom 18, centred east of the corner,
  with the pop-up open and `crash=k0` kept. Without the new step it fails:
  no pop-up.
- `make check`: passed.

## Review, loop `map-share-2`, round 2 of 3

**Round 2 verdict — Accepted.**

- **MS-001 — Resolved.** I replayed the round 1 Chrome case with 81 synthetic diagrams at one junction and checked a second map with 181 diagrams. On the 320 px map, the selected crash was shifted 211 px and 315 px from the junction respectively. In both cases the adjusted zoom-18 framing brought the drawn dot into view, opened the correct pop-up and kept the crash key. Reopening the resulting phone link preserved its address and pop-up.

All 332 targeted tests in `tests/test_site.py`, `tests/test_movement_page.py`, `tests/test_report.py` and `tests/test_map_terms.py` passed. No new findings.
