# Review: city-pictures

One file per task or PR. The implementer and reviewer take turns appending; neither
rewrites the other's text. Move to `plans/archive/` when the task completes.

## Current state

Updated in place each round.

- Status: complete (accepted in round 1)
- Next action: commit and pull request
- Base commit: `12d106b` (main); snapshot: `/tmp/bsc-review/city-pictures-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `city-pictures-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-city-pictures`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Sent (UTC): `2026-12-04T22:14:16Z`; expires (UTC): `2026-12-04T23:14:16Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria (issue #89, finding D3):
  1. The picture of the crash map and of each routes map on a city's page is of
     the map alone (no panels, key or controls that look live), made as the home
     page's small pictures are (`small_map`, now with `window` and `size`).
  2. Each is a WebP file of 900 by 600 pixels (`crash-map.webp`,
     `routes-<study>/map.webp`), with `width` and `height` on the `<img>` and
     `loading="lazy"`. No PNG screenshot of a whole page is written any more.
  3. The page shows the whole picture, three to two, at most 36rem wide; the crop
     to 320 px high and the routes picture's `object-position` are gone.
  4. The crash map's picture is what the map opens on (no `#lat,lon,zoom`): the
     map fits its city's crashes to its window, where the config's framing, chosen
     for another shape of window, cut the south of one city at 3:2. The small home
     pictures keep the framing as before.
  5. With no browser, or `--no-thumbnails`, the page links the map in words.
- Changed areas: `src/bike_safety_ca/site/build.py` (`small_map`, `build`,
  `city_page`, two constants), `site/style.css`, `tests/test_site.py`,
  `docs/guide.md`.
- Changed expectation: the home-page pictures test counted 3 pages photographed
  alone; it is 6, the three city-page pictures now being of the map alone too,
  and it also asserts that nothing else is photographed.
- Verification:
  - `make check` | staged tree | lint clean, mypy clean, 861 passed | slow tests deselected as usual | bsc-implementer
  - The real site built with pictures: the eight pictures total 334 KB (12 to 67 KB
    each); one city's three were about 2.1 MB as PNG. On that city's page the
    pictures measure 358 by 239 px at 390 wide and 576 by 385 at 1280, with no
    sideways scroll. I looked at all four crash-map pictures: each shows its whole
    city. | bsc-implementer
- Condition inventory: `test_a_city_page_shows_its_maps_alone_in_small_files`
  (new), `test_the_home_page_shows_small_pictures_of_each_city_s_maps` (count),
  `test_a_small_picture_is_of_the_map_alone` (unchanged).
- Settled decisions (do not re-report):
  - A crash map made before it fitted its opening view to the city's crashes
    (before PR #98) gives a picture of its fixed opening frame; the published
    maps have been rebuilt.
  - One file per picture, no `srcset`: 900 px serves a phone at three times
    density and the desktop column, in tens of kilobytes.
- Known limitations: D9's small points of #89 are not in this change.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Review, round 1 of 3

Loop `city-pictures-1`. **Verdict for round 1: Accepted.**

No correctness findings. The staged build uses the crash map's opening view for the city-page picture and preserves the home-page framing. Both types of city-page picture use an uncropped 3:2 layout, and the maps remain reachable by text links when pictures are unavailable.

All 69 tests in `tests/test_site.py` passed against the snapshot. A separate Chrome capture of a made-up map produced a 900 by 600 WebP with the map filling the frame and its controls hidden. The implementer verified the published map framing and responsive layout on the real site.
