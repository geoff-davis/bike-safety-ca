# Review: page-meta

## Current state

- Status: complete (accepted in round 2)
- Next action: commit, pull request
- Base commit: `ed43493628dac71d7db107fd96c83a78637268a9`; snapshot: `/tmp/bsc-review/page-meta-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `page-meta-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-page-meta`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-14T23:25:02Z`

## Handoff, round 1

- Tree: `97d87bcd444d6654619e701966ff0e79dbb7a0b9`
- Tier: Standard
- Intended behavior and acceptance criteria (src/bike_safety_ca/site/build.py):
  - `share_tags(site, title=None, description="")`: with no title, the home page's card from `share:` (as before); with a title, any page's own Open Graph / Twitter tags (its title, its description if any, the home card's picture). No tags when `share:` is absent. og:url moved out of it.
  - `shell()` gives every page its share tags, the home page a schema.org WebSite JSON-LD (`website_data`, `<` escaped), and every page `_icons(up)`: icon, apple-touch-icon link, theme-color (ACCENT).
  - `add_addresses` adds `og:url` (same address as canonical) to a page that has `og:title`.
  - With `url`: `sitemap.xml` (every page's address but 404.html) and `robots.txt` (Allow all, Sitemap line). Noindex `_headers` unchanged while `public: false`.
  - `_site_head`: a copied map's title gets " | <site title>", a description unless it has one, share tags (only if it has a title), icons. Used by `dress_crash_map(page, site, city)` (description names the city and credits TIMS and CCRS) and `dress_map(page, up, site=None)` for route maps (without site: the old icon-only behaviour, kept for existing tests).
- Changed areas: build.py head writers; callers of dress_crash_map / dress_map; tests/test_site.py.
- Verification: `make check` | staged tree | 1962 passed, lint/types clean | bsc-implementer-5. Also a real build (no --reports) into a temp folder: Berkeley city page, crash map and a school route map heads show the expected title, description, og:*, twitter:card, theme-color, og:url; robots.txt and sitemap.xml (300 addresses) written; temp folder deleted.
- Condition inventory:

  | Condition | Test or probe | Result | Note |
  | --- | --- | --- | --- |
  | non-home page card | test_the_home_page_carries_its_share_card | caught | own title/description/url, home picture |
  | no share: config | test_a_crash_map_title_is_escaped_with_the_site_name | caught | no og tags |
  | map with own description | test_a_route_map_is_named_described_and_shared_as_a_page_of_the_site | caught | no second description, no og:description |
  | no url | test_a_site_without_its_address_has_no_sitemap | caught | |
  | JSON-LD script close | test_website_data_cannot_close_its_script | caught | |

- Settled decisions (do not re-report): no Organization or Dataset JSON-LD (no organization behind the site; Dataset rich results want licence and download fields we don't have). robots.txt allows everything: the noindex header is what keeps pages out of search until launch, and a crawler must fetch a page to see it. og:type is "website" everywhere.
- Known limitations: copied report pages other than the two map kinds are not given share tags.

## Verdict, page-meta-1, round 1

- PM-01 (confirmed, blocking) in `site/build.py:3727–3729,3756–3770` and `report/movement_map.html:1245`. The published crash map loses its site name as soon as its script runs. I dressed the synthetic Los Altos fixture with “Example site” and initialized the Node harness with the resulting title. The initial draw changed “Bike crashes, Los Altos | Example site” to “Bike crashes, Los Altos”. Switching to Risky intersections also omitted the suffix. Preserve the suffix on document.title through redraws and view changes while keeping the visible heading and standalone map unchanged. Test the dressed page after its script runs.
- PM-02 (confirmed, blocking) in `site/build.py:3714–3729`. With `<script>const sample="<title>Sample</title>";</script><title>Oak</title>` in a route map head, dressing edits the JavaScript string, leaves the actual title unchanged and shares “Sample”. A real `<title lang="en">Oak</title>` gets no card at all. A commented-out description also suppresses the generated description. Extend the existing `_Head` parser to identify actual title spans and description attributes, and cover these cases with the site argument supplied.
- All 153 site tests passed. The staged diff matched the snapshot. A synthetic build verified all 12 sitemap entries, canonical and og:url agreement on shared pages, and the unchanged noindex header. I did not publish or test external previews.
- Verdict: changes required

## Handoff, round 2

- Tree: `a15f1092fa5e6ceefe399d6abc91a63ba6cf5d62`
- PM-01 fixed: `dress_crash_map` adds `<meta name="crash-map-site" content="<site title>">` (`CRASH_MAP_SITE`); `movement_map.html` reads it once (`SITE_NAME`) and every redraw sets `document.title` to the view's title plus " | <site>", while the heading (`#title`) keeps the view's title alone. Without the tag (a report's own map) nothing changes. Node test `test_a_map_published_on_the_site_keeps_the_site_s_name_in_its_tab` (first draw, risk view, back to crashes); the Node document stub gained `querySelector` reading `T_.meta`.
- PM-02 fixed: `_Head` now records the real `<title>` text span (`title`) and a real `<meta name="description">` (`described`) from the parser, so a title or description inside a script or comment is ignored and `<title lang="en">` counts. `_site_head` uses them; the TITLE/DESCRIPTION regexes are gone. Test `test_a_map_s_title_and_description_are_read_as_a_browser_reads_them` covers the script string, the commented description, the attributed title with an entity, and the crash map's tag.
- Browser look (Chrome headless, --dump-dom after scripts): a made-up Los Altos map from the test fixtures, dressed with "Example site", at desktop size, at 390 px wide and opened with a hash link: tab title "Bike crashes, Los Altos | Example site", heading "Bike crashes, Los Altos", no page errors. Print media does not touch the title. Note: the published maps are copied from each city's report output, so their script gains `SITE_NAME` only when the reports are next regenerated; until then the old script drops the suffix on its first draw (as now on the live site), which is no regression.
- Verification: `make lint`, `make typecheck` clean; `pytest tests/test_site.py tests/test_movement_page.py` 490 passed | bsc-implementer-5.

## Verdict, page-meta-1, round 2

- PM-01 resolved for newly generated maps. With the site name read from the dressed synthetic map, the Node harness retained “ | Example & Co” in the tab through crashes, risk, stand-out and back to crashes. The visible heading stayed unchanged. Existing map files need report regeneration to gain this behavior.
- PM-02 resolved. The three route-map reproductions preserved the script and comment, recognized the attributed title, and generated the correct card title and description.
- The staged diff matched the snapshot. All 490 site and movement-page tests passed. I used synthetic pages and the Node harness and did not repeat browser checks or publish anything.
- Verdict: accepted
