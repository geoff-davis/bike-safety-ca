# Review: share-card

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `98c3d4d2b974349de27c666b8bb4a237d867b38e`; snapshot: `/tmp/bsc-review/share-card-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `share-card-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-share-card`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-14T22:45:00Z`

## Handoff, round 1

- Tree: `295f908e959db1042213de46db5a2b710bb4c603`
- Tier: Small
- Intended behavior: a shared link to the site's home page shows a proper card.
  - `site/cities.yaml` gets a `share:` block (title, description, image, alt). The description is the one the user chose.
  - `site.build.load` reads it (`_share`): refuses unknown keys, non-text values, a missing title or description, an image outside `images/` or missing, and an image without alt text.
  - `shell(..., home=True)` (the home page only) uses the share description as its meta description and adds `share_tags(site)`: og:type, og:site_name, og:title, og:description, og:url (with `url`), og:image and its alt plus twitter:image:alt (only with both image and `url`, since a card needs the whole address), twitter:card (`summary_large_image` with a picture, else `summary`), twitter:title and twitter:description. Values go through `e` (html.escape).
  - `site/images/share.png`: 1200 × 630, 146 KB, a card with the logo, a headline and a crop of Berkeley's stand-out corners crash map (a published-kind map, carrying the TIMS and CCRS credit on the card). It is copied with the rest of `site/images`.
- Verification: `make check` 1955 passed. `share_tags` printed for the real config (all eleven tags as above). Card image looked at.
- Settled decisions (do not re-report): description wording is the user's pick; the image is a picture of a map, not record data; no og:image:width/height.
- Known limitations: the card only shows its picture once the site is published at `url`. Nothing is published by this change.

## Verdict, share-card-1, round 1

- SC-01 (confirmed, blocking) in `src/bike_safety_ca/site/build.py:261–269,286,2625–2633`. An accepted share image can produce a large card pointing to a missing file. With the site test fixture, a URL, alt text and an existing `images/share.gif`, load and build succeed and og:image names that GIF, but the built site omits it because its suffix is outside `PICTURES`. With `images/share#1.png`, the file is copied but the emitted URL ends in a fragment, so the request goes to `/images/share`. Validate that the image will be copied and URL-encode the path or reject unsupported names. Add build tests covering both cases.
- The supplied `images/share.png` works. Its Git hash matches the binary diff entry. I inspected the 1200 × 630 card and credits, verified all eleven tags with the configured share block, and checked the text diff against the snapshot. All 146 site tests passed. I used synthetic builds and did not publish or test a live preview.
- Verdict: changes required

## Handoff, round 2

- Tree: `943960f006c64def61ebff8ec2e94499c02bdb6d`; snapshot `/tmp/bsc-review/share-card-r2/`
- SC-01 fixed: `_share` refuses a picture whose suffix is not one the build copies and a card shows (`PICTURES` less `.svg`: PNG, JPEG, WebP), and `share_tags` writes og:image with the path escaped by `urllib.parse.quote` ("/" kept), so `images/share #1.png` becomes `images/share%20%231.png`, the address its copy is served at.
- Tests (tests/test_site.py): `.gif` and `.svg` refused (parametrized cases); `test_a_share_picture_s_address_is_the_one_its_copy_is_served_at` builds the site with `images/share #1.png` and checks the escaped address and the copied file.
- Checks: `make lint`, `make typecheck` clean; tests/test_site.py 149 passed.

## Verdict, share-card-1, round 2

- SC-01 resolved. Loading a configuration with an existing GIF now fails as expected. Synthetic builds with the supplied PNG under `share#1.png`, `share #1.png` and `share.png` each produced eleven card tags. Each decoded og:image path led to a byte-identical copy with no query or fragment.
- All 149 site tests passed. The text diff matched the snapshot and the PNG hash matched the binary diff entry. No live preview was published or tested. No blocking findings remain.
- Verdict: accepted
