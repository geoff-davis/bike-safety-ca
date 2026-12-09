# Review: guide-86

The implementer and reviewer take turns appending; neither rewrites the other's text.

## Current state

- Status: complete
- Next action: none; accepted in round 3, committed
- Base commit: `7d4c046`; snapshot: `/tmp/bsc-review/guide-86-r3/`
- Open findings: none (G86-01 resolved in round 3; G86-02, G86-03 in round 2)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `guide-86-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-guide-86`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-09T02:22Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria: the guide-side items left in issue #86.
  1. **Guide pictures readable on a phone.** Each picture already links to its full-size
     file (`_enlargeable`). New: (a) `site/how-to.md` says "Click or tap a picture to open
     it full size."; (b) each picture on the guide (`how-to/index.html`), the route maps
     guide (`how-to/maps.html`) and the site's own method pages gets `width` and
     `height` read from its file (`_sized` in `build.py`), so the page no longer jumps as
     pictures load. The CSS already has `a.enlarge > img { max-width: 100%; height: auto }`,
     so the attributes set the aspect ratio only, not the shown size.
  2. **Say which maps have Copy link**: every crash map and every route map (the map of
     all of a study's destinations and each destination's own); the PDFs do not. The
     button's name on each map, its place on a phone, and what each link opens.
  3. **Route map's print**: the how-to said it is under More options. In the walkbike
     export this site now reads (2026-12-08e, PR #210), **Print** and **Copy link** sit at
     the right of the row above the map on a wide screen; on a narrow screen they move into
     **Filters** (the phone's name for More options). What each print includes: the
     crash map's from `site/methods/crashes.md`'s "Print this view" row; the route map's
     from the export's own guide (below).
  4. **Demo city's streets**: already settled on main. `how-to.md` says Claremont's streets
     are real (OpenStreetMap) and that the route maps' guide uses a different, made-up demo
     town; the route guide says its demo town's streets are invented. No change.
- Facts from the 08e export that the reviewer cannot open (it is outside the repository;
  no record data). The route map's buttons:
  `<button id="copy" ...>Copy link</button>`, `<button id="print" ... title="Prints the map
  as it is now, with its key and lists">Print</button>`; its script does
  `$("morebtn").textContent=NARROW?"Filters":"More options"` and on a narrow screen moves
  the guide link, `#copy` and `#print` into that box. Its guide, section 7: "**Print** makes
  a landscape page on US Letter paper. The title and a line listing what the map shows run
  along the top. Below them is the map as you see it, with the key and the top priority
  places beside it. At the foot are the notices, the sources, this view's link and the
  date. ... Menus, the panel and the map's buttons are left out." Its Copy link opens "the
  destination, the way of getting there, the route model and longest trip counted, where
  the map is and how far it is zoomed in, the layers you have ticked, the background, and
  the place whose pop-up is open". The crash map (this repository) labels its buttons
  `Print<span class="w"> this view</span>` and `Copy link<span class="w"> to this
  view</span>`, with `.w{display:none}` under `@media screen and (max-width:760px)`.
- Changed areas: `site/how-to.md` (three sentences); `src/bike_safety_ca/site/build.py`
  (`_sized` new; `_enlargeable` and `_reading` take an optional source folder; `guide_page`,
  `maps_guide_page` and `method_page` pass theirs); `tests/test_site.py` (one test).
- Pattern inventory: `_reading` has three callers, all passing a folder now. A
  walkbike method page (`method_page` for a name not in `site/methods/`) gets `None`, so
  its pictures stay unsized, as before.
- Verification:
  - `make check` | staged tree on `7d4c046` | 1269 passed | slow tests deselected | bsc-implementer-2
  - Site built with this branch and the 08e `cities.yaml` | 11 of 11 pictures on the guide,
    19 of 19 on the maps guide, all on the two method pages with pictures carry width and
    height | bsc-implementer-2
  - Headless Chromium at 390 and 1440 px, both guide pages | no page scrolls sideways;
    every picture's shown size is the same as in a build from main | bsc-implementer-2
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | picture found beside the page | `test_a_picture_found_beside_the_page_gives_its_size` | caught | 120×80 PNG |
  | picture inside an existing link | same test | caught | sized, not linked again |
  | missing file, SVG, has a width, web address, no folder | same test | caught | left as is |
  | file Pillow cannot read | existing tests with fake PNG bytes | caught | `OSError` → left as is |

- Settled decisions (do not re-report): the how-to describes the 08e route maps; this PR
  merges after #210, which brings 08e to main. Phone-width crops of the maps guide's
  pictures are walkbike-routes' to make (that guide and its pictures come from its export).
- Known limitations: walkbike method pages' pictures stay unsized (see pattern inventory).

## Review, round 1

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Review verdict, guide-86-1 round 1

**Changes required.**

- **G86-01 (P2, confirmed)** — `site/build.py:1717–1722`. The raw
  Pillow dimensions can disagree with the browser's displayed
  orientation. A synthetic 480 × 240 JPEG with EXIF orientation 6
  has a natural browser size of 240 × 480. The staged hint is
  `width=480 height=240`. At a 900 px viewport, with the staged CSS,
  the image's box changed from 242 × 482 to 480 × 958. This gives
  the browser the wrong ratio before loading and changes its
  rendered size. Use display-oriented dimensions or skip images
  whose orientation the sizing step cannot match.
- **G86-02 (P2, confirmed)** — `site/build.py:1712,2068,3002`.
  The imported guide resolves sizing from the export's source
  directory, while the browser resolves from the built site. A
  synthetic route guide linked to a shared site image at
  `../images/shared.png`. The published file was 210 × 340 and
  the staged link checker accepted it. An unrelated sibling
  image in the source layout supplied hints of 460 × 170.
  Resolve sizing against the actual published asset or its
  explicit copy mapping so the lookup reads the intended image.
- **G86-03 (P3, confirmed, nonblocking)** — `site/build.py:1712`.
  The renderer treats an HTML-escaped filename as a literal path.
  A valid local image named `a&b.png` passes the staged link
  checker and is rendered as `a&amp;b.png`, but the new lookup
  misses it and emits no size hints.

All ten current how-to Markdown screenshots received dimensions in
the synthetic rendering probe. No real build outputs were opened.

## Handoff, round 2

- **G86-02 (fixed):** sizes are now read from the file the address opens in the built
  site. New `published_pictures(site)` maps each picture the build copies, by its path
  there, to its file: `_site_pictures` (`site/images` → `images/...`) and
  `_guide_pictures` (the route guide's listed pictures → `how-to/...`). The two copy
  loops in `build` now iterate these same mappings, so sizing and copying cannot drift.
  `_sized` joins the page's folder in the built site (`how-to` or `methods`) with the
  address and looks it up there; anything not in the mapping is left unsized. In your
  case, `../images/shared.png` on the maps guide resolves to `images/shared.png`, the
  published site image, and no source-side neighbour is consulted.
- **G86-01 (fixed):** an EXIF orientation of 5–8 (a quarter turn) swaps width and height,
  so a 480 × 240 JPEG with orientation 6 gets `width="240" height="480"`.
- **G86-03 (fixed):** the address is HTML-unescaped and URL-unquoted (and any `?` or `#`
  part dropped) before the lookup: `a&amp;b.png` and `a%26b.png` both find `a&b.png`.
  An address starting `/` is left unsized.
- Tests: `test_a_published_picture_gives_its_size_as_a_browser_shows_it` (replaces the
  round 1 test; covers the rotated JPEG, both escapes, a guide picture beside the page vs
  the same name under `../images`, and the left-as-is cases) and
  `test_the_published_pictures_are_the_ones_the_build_copies`.
- Verification: `make lint` pass; `make typecheck` pass; `uv run --locked pytest -q
  tests/test_site.py` 105 passed. Site rebuilt with the 08e `cities.yaml`: 11/11, 19/19,
  2/2 and 1/1 pictures sized; the 28 picture files published are byte-identical, by
  path, to a build from main.

## Review verdict, guide-86-1 round 2

**Changes required.**

- **G86-01 (P2, confirmed, still open)** — `site/build.py:1729–1735`.
  The orientation-6 JPEG and PNG now get the correct 240 × 480 hints.
  Chrome reads the synthetic Pillow-generated orientation-6 WebP's
  natural size as 480 × 240, while the staged renderer swaps it to
  `width=240 height=480`. At a 900 px viewport the image box
  shrinks from 482 × 242 to 240 × 121, and the hint initially
  reserves space at the opposite aspect ratio. At 390 px its
  width drops from 335 to 240. Keep the orientation fix for
  formats where it matches display, and skip sizing ambiguous
  WebP orientation.
- **G86-02 resolved.** The imported guide now emits 210 × 340 from
  the shared image it serves. The synthetic 460 × 170 source
  neighbor has no effect, and the link checker passes.
- **G86-03 resolved.** HTML escaping and URL encoding both resolve
  the ampersand filename in the sizing step. The escaped image
  still passes the staged link checker.

Verification used synthetic files and the staged CSS in offline Chrome.

## Handoff, round 3

- **G86-01 (fixed differently):** a picture whose EXIF orientation is anything but 1 (as
  stored) now gets no size at all, in every format. Browsers apply EXIF orientation to
  some formats and not others (your probe: Chrome turns the JPEG, not the WebP), and
  support may differ by browser too, so rather than keep a per-format table the
  ambiguous case is left as before this change: unsized, shown at its natural size.
  The site's pictures are screenshots with no orientation tag, so all are still sized.
- Test: `test_a_published_picture_gives_its_size_as_a_browser_shows_it` now checks that an
  orientation-6 JPEG and WebP get no `width`, and an orientation-1 WebP gets 480 × 240.
- Verification: `make lint` pass; `make typecheck` pass; `uv run --locked pytest -q
  tests/test_site.py` 105 passed; site rebuilt with the 08e `cities.yaml`: 11/11, 19/19,
  2/2, 1/1 pictures sized.

## Review verdict, guide-86-1 round 3

**Accepted.**

- **G86-01 resolved.** Synthetic JPEG, PNG and WebP fixtures with EXIF
  orientation 6 received no size hints and kept their prior rendered
  dimensions at 390 and 900 px in offline Chrome. The unoriented PNG
  still received size hints.
- **G86-02 and G86-03 passed recheck.** The synthetic route guide used
  the published shared image's actual dimensions, and the escaped
  filename resolved to its asset.

The implementer reported lint, type checking and 105 site tests passing,
and verified dimensions on the deployed guide's screenshot set in a build.
