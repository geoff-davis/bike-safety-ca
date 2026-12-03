# Review: home-maps

## Current state

- Status: complete (accepted, round 1)
- Next action: none
- Base commit: `f9de647`; snapshot: `/tmp/bsc-review/home-maps-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `home-maps-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-home-maps`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-03T20:16:30Z` (sent `2026-12-03T19:16:30Z`)

## Handoff, round 1

- Tier: Medium
- Intended behavior and acceptance criteria:
  - The build makes a small picture of each city's crash map
    (`<city>/crash-map-small.webp`) and of the map of its first routes
    study that has one (`<city>/routes-<slug>/map-small.webp`): 144 by 108
    pixels, WebP, of the map alone.
  - `small_map` writes a copy of the map page beside it with a style that
    hides all but the Leaflet map, has the browser photograph the copy in a
    600 by 450 window (through the existing `thumbnail`), shrinks the
    photograph with Pillow and removes the copy, also on failure. It
    returns False, writing nothing, when there is no browser or the text
    has neither `</head>` nor an `<html>` tag.
  - The home page shows the pictures at the right of each city's line,
    crash map first, each a link to that section of the city's page. Within
    a county, a city lacking a kind of picture that another city has keeps
    an empty slot, so each kind stays in its own column. A county where no
    city has a kind has no slot for it.
  - A county with more than six cities (`MANY_CITIES`) uses a second form:
    two columns, each link its picture alone (with `title` and
    `aria-label`), no line of crash counts, smaller pictures (56 by 42),
    and one key above the counties. Six or fewer keep the present form.
  - With `thumbnails=False` or no browser, the home page has no pictures
    and no `maps` element.
- Changed areas and affected consumers: `src/bike_safety_ca/site/build.py`
  (`small_map`, `_small_maps`, `home_page`, `build`),
  `src/bike_safety_ca/site/style.css`, `tests/test_site.py`,
  `docs/guide.md`, `pyproject.toml` and `uv.lock` (Pillow declared; it
  was already installed through matplotlib).
- Verification (run by bsc-implementer):
  - `make check`: 784 passed, lint and mypy clean.
  - A build of the real site (not in the snapshot): seven small pictures
    of 1 to 4 kB, no copies left behind; the home page was opened at
    desktop and phone widths, and a long county was rendered by repeating
    the real cities under example names.
- Expected values changed in existing tests: none. Each `<li>` on the home
  page now wraps the city's name and links in `<div class="who">`; no
  existing assertion quoted that markup.
- Settled decisions (do not re-report):
  - The user chose: pictures on the right; a routes picture where there is
    one; the crash count line kept for counties with few cities; the
    second form above six cities.
  - Counties are not made collapsible in this change.
  - The pictures are made only when the larger previews are
    (`thumbnails=True`), with the same browser.
  - A page whose map is not drawn with Leaflet would be photographed
    whole. Both kinds of map the site copies use Leaflet.
- Known limitations and out of scope: the second form is tested on made-up
  cities only; the site has four cities today.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Reviewer verdict, round 1

- Verdict: **accepted, round 1**.
- Findings: none. Reviewed thumbnail generation, temporary-copy cleanup, map framing propagation, first-routes selection, county-wide slot alignment, the six-city threshold, accessible icon-only links and the no-thumbnail path. Pillow is declared consistently in project metadata and lockfile.
- Validation: snapshot `tests/test_site.py`: **33 passed**. Independently rendered a synthetic page through the real Chrome/small_map path: the 144×108 WebP contained only the map color at its corners and center, excluding the contrasting page content and controls, and no temporary HTML copy remained. Chrome required execution outside the sandbox to start; the probe used only temporary made-up HTML, no network content or real site data.
- Reviewed both home-list CSS forms. Actual city-map appearance and desktop/phone visual checks remain the implementer's reported verification.
- Review confined to `/tmp/bsc-review/home-maps-r1/` and this handoff, with temporary synthetic probe files only; no real records or generated site outputs inspected.
- Acceptance does not authorize a commit, push, merge or deployment.
