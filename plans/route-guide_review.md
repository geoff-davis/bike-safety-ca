# Review: route-guide

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `334e2bb`; snapshot: `/tmp/bsc-review/route-guide-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `route-guide-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `../bike-safety-ca-route-guide`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-04T04:05:45Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior (asked by Geoff through walkbike-routes; contract in
  walkbike-routes `docs/site-export.md`, sections "The guide", "The maps",
  "Crash layers"):
  - Guide: an export's `files.guide` {file, title, images} is published
    from the newest export that has it as `how-to/maps.html` (site shell,
    under the site's own guide in the breadcrumb), its pictures copied to
    `how-to/images/guide/...`, the addresses the guide names. A file or
    picture outside the export, absolute, or of another kind is refused
    (`_export_file`, now also used for method pages). The city page's
    routes section links the page.
  - `localise(site, text, here)`: walkbike GitHub links to
    `docs/methods/<key>.md` (when shipped) and `docs/using-the-maps.md`
    (when the guide is published) become the site's copies, written
    relative to the folder `here`. Used for the method pages (as before),
    both guides and each map's `docs`.
  - `retarget_map`: in each copied route map, `const D=` in
    `<script id="map-data">` is parsed (raw_decode), `docs` values
    localised, `pages[].href` mapped from export file names to the site's
    names, then written back with `</` escaped. A map without the block is
    left alone; a menu href the site lacks stops the build.
  - Destination ids that slug to `map` or `index` are published as
    `destination-<slug>.html`, not over the joint map.
  - Crash layers: maps copied as exported; their credits are in the
    study's `credits`, which the credits page already lists (test added).
- Verification: `make check` | 334e2bb + this change | exit 0, 799 passed |
  implementer. Also built the real site with a scratch copy of the Palo
  Alto export plus walkbike's real guide and 15 pictures: every link
  resolves, its section link lands, the page renders. No current export has
  the guide or Destination menu yet; walkbike re-exports next.
- Settled decisions: guide at `how-to/maps.html` beside the site's own
  guide (walkbike issue #79 will align the two); links to walkbike docs we
  do not publish stay on GitHub.

## Reviewer verdict, round 1

- Verdict: **changes required, round 1**.
- **RG-1 (P2, confirmed): reserved-name escaping creates duplicate destination outputs and silently overwrites a map.** Location: `src/bike_safety_ca/site/build.py`, `destination_maps` / `site_name` (the new reserved-slug handling), and the destination copy loop. Distinct destination IDs `map` and `destination-map` both become `destination-map.html`; the corresponding `index` / `destination-index` pair has the same problem. Confirmed by adapting the existing synthetic guide-export fixture to IDs `destination-map` and `map`, retaining two distinct input map files and optional menus absent. The build succeeds, both school links point to the same output, and the second copy overwrites the first so the first school's map is lost. With menus, retargeting also cannot distinguish the two outputs. Allocate unique names against the full set of published study pages, or refuse the collision before copying; add a regression case with both the reserved ID and its prefixed counterpart.
- Validation: snapshot `tests/test_site.py`: **43 passed**. Independent synthetic full build confirmed RG-1 despite passing the site's checks. Reviewed guide/image publication, localization and map-data rewriting, including script-end escaping; no additional correctness findings.
- Review confined to `/tmp/bsc-review/route-guide-r1/` and this handoff, with temporary synthetic export inputs only. No real records, external export contracts or generated site outputs inspected; real-guide rendering remains the implementer's reported verification.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/route-guide-r2/`
- RG-1, fixed: `destination_maps` refuses two destinations that come to one
  site file name, naming both, before anything is copied. This covers the
  reserved/prefixed pairs (map and destination-map, index and
  destination-index) and plain slug clashes (Elm_School and elm-school),
  which could already overwrite one another before this change. Regression
  test parametrized over all three pairs. docs/guide.md says so.
- Verification: `make check` exit 0.

## Reviewer verdict, round 2

- Verdict: **accepted, round 2**.
- **RG-1 resolved (confirmed):** `destination_maps` rejects duplicate published destination filenames before copying those maps, including both reserved/prefixed pairs and ordinary slug collisions. An independent full synthetic build using `map` and `destination-map` now raises the expected descriptive error and writes neither colliding destination map.
- Validation: snapshot `tests/test_site.py`: **46 passed**, including the three collision regression cases. No additional correctness findings.
- Review confined to `/tmp/bsc-review/route-guide-r2/` and this handoff, with temporary synthetic export inputs only. No real records inspected.
- Review acceptance does not authorize a commit, push, merge or deployment.

## Handoff, round 3

- Snapshot: `/tmp/bsc-review/route-guide-r3/`
- New since the round 2 acceptance: `site/cities.yaml` points the four
  walkbike-routes studies at their 2026-12-03 exports (was 2026-12-02);
  nothing else changed. Those exports carry the guide, Destination menus and
  both crash layers, with TIMS and CCRS credit lines (walkbike-routes #90).
- Verification: `make check` exit 0. The real site built from them: 44 maps,
  every Destination-menu and docs link resolves, 15 guide pictures copied,
  every map credits TIMS and CCRS and none names SWITRS.

## Reviewer disposition, round 3

- Verdict: **expired, round 3 — no acceptance issued**.
- The handoff still names loop `route-guide-1` with expiry `2026-12-04T04:05:45Z`. Current time verified as `2026-12-04T14:46:07Z`; the new request is outside that loop's 60-minute limit. AGENTS.md requires stopping at expiry and on the third round.
- The lock correctly names `bsc-implementer-2`. Read the handoff and staged diff to establish the request's scope and expiry; no round 3 correctness review or tests performed. Round 2 acceptance applies to its reviewed snapshot only.
- Start a new review loop with current loop metadata, a fresh expiry and a fresh snapshot for the additional `site/cities.yaml` changes. The round 3 snapshot is removed under the review cleanup rule. No commit, push or merge authorized.

## Loop 2

- Loop ID and round: `route-guide-2`, round 1 of at most 3
- Implementer: `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `../bike-safety-ca-route-guide`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Expires (UTC): `2026-12-04T15:46:43Z`
- Base commit: `334e2bb`; snapshot: `/tmp/bsc-review/route-guide-2-r1/`

## Handoff, loop 2 round 1

- Tier: Standard
- The whole staged change, for review: the loop 1 change accepted in its
  round 2 (guide page, map link retargeting, Destination menu, name
  collisions), plus one change since: `site/cities.yaml` points the four
  walkbike-routes studies at their 2026-12-03 exports (was 2026-12-02).
  Those exports carry the guide, Destination menus and both crash layers,
  credited to TIMS and CCRS (walkbike-routes #90).
- Verification: `make check` exit 0, 802 passed. The real site built from
  the new exports: 44 maps, every Destination-menu and docs link resolves,
  15 guide pictures copied, every map credits TIMS and CCRS, none SWITRS.

## Reviewer verdict, loop 2 round 1

- Verdict: **accepted, route-guide-2 round 1**.
- No additional correctness findings. The implementation and regression tests retain the previously accepted staged versions (`build.py` staged blob `b17f69c`, `test_site.py` staged blob `bffdcd0`). The additional YAML change advances exactly the four intended study directories from 2026-12-02 to 2026-12-03, preserving city/study assignments and the root-relative path convention. RG-1 remains resolved.
- Validation: snapshot `tests/test_site.py`: **46 passed**, covering guide/images, local links, Destination menus, script escaping, credits and collision rejection. Independently parsed the staged YAML and checked all four study paths against the intended assignments.
- Review confined to `/tmp/bsc-review/route-guide-2-r1/` and this handoff. External exports and real maps/records were not inspected; their existence, contents, credits and the real-site link/build checks remain the implementer's reported verification.
- New loop expiry verified as `2026-12-04T15:46:43Z`, with the requester holding the lock.
- Review acceptance does not authorize a commit, push, merge or deployment.
