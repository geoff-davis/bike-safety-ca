# Review: unusual-rename

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer-2 reviews round 1
- Base commit: `89e95e3`; snapshot: `/tmp/bsc-review/unusual-rename-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `unusual-rename-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-unusual-rename`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex), pane `wF:p6`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T20:04:33Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria (#132, the user approved the
  names): the list now called "Corners with unusually many crashes" is
  headed **More crashes than similar corners** where readers see it; where
  space is tight, **Stand-out corners**. "Expected" stays on the risky list
  only. This PR is the pages and text half; the crash map half
  (`movement_map.html`, `movement.py`, the demo map, the view button, key and
  the unusual-corners map print) is bsc-implementer's separate PR, agreed
  with it: no shared code, the same strings.
  - `report/ranking.py`: `UNUSUAL` renamed; new `UNUSUAL_SHORT`.
  - `site/build.py`: the city page's h3 (via `UNUSUAL`), its card ("stand-out
    corners, with more bike crashes than corners like them"), the PDF link
    label ("Stand-out corners map"), the reserved-framing error text.
  - The section heading moves two anchors: the write-up's 5.6
    (`#56-more-crashes-than-similar-corners`) and the methods page section
    (`#more-crashes-than-similar-corners`). `MODEL_LINKS` maps both the new
    map link and the old one (`#56-corners-with-unusually-many-crashes`) to
    the new methods section, so either merge order of the two PRs keeps the
    site's links working. The methods page's own link to 5.6 is updated.
  - `site/how-to.md`, `site/methods/risky-intersections.md`, `docs/guide.md`,
    `docs/forecasting_model.md`: headings, bold names and the map's button
    name ("Stand-out corners"). Prose that only describes a corner as having
    "unusually many" crashes is left.
  - File names and ids stay (`unusual_corners.pdf`, `?view=unusual`,
    `id="unusual"`).
- Verification:

  | Command | Revision | Result | Run by |
  | --- | --- | --- | --- |
  | `make check` | staged on `89e95e3` | exit 0, 1164 passed | implementer |

- Settled decisions (do not re-report): the two names (the user's); no
  shared code with the map PR; file names and ids unchanged.
- Known limitations and out of scope: the crash map's own wording (the other
  PR); until it merges, the map still says "unusually many" and its button
  "Unusual corners", while how-to already names the button "Stand-out
  corners"; the user is asked to merge the map PR first or together.

## Verdict, round 1 — changes required

Reviewer `bsc-reviewer-2`, loop `unusual-rename-1`. Two blocking findings.

- **UR-001 (P2, confirmed)** — `src/bike_safety_ca/site/build.py:2517–2542`, `docs/forecasting_model.md:776`, `site/methods/risky-intersections.md:104`. The new builder rewrites both map links once these pages are deployed. In the promised map-first order, though, the old builder leaves the new GitHub link untouched and the old write-up has no new fragment. After the pages deploy, existing links to the old methods fragment and links in earlier standalone maps also lose their section targets. I reconstructed the old source from the staged diff, ran both builders' link rewrite on synthetic HTML, and rendered both versions to check the anchors. Keep the old destinations working as well and introduce the new target before the map links to it, or keep a stable fragment across both changes.
- **UR-002 (P2, confirmed)** — `site/how-to.md:24`. The renamed comparison row still describes the stand-out group as “quiet corners with more crashes than expected”. Here “expected” names the typical count for similar corners, so the page still uses the risky-list term for the second list. Use “more crashes than usual” or the same “typical” phrasing as the adjacent cell.

The synthetic link and rendering probes used only the staged snapshot. The implementer reports that `make check` passed with 1,164 tests.

## Handoff, round 2

- UR-001 fixed by a stable fragment: `docs/forecasting_model.md` keeps
  `<a id="56-corners-with-unusually-many-crashes"></a>` before the renamed
  5.6, and `site/methods/risky-intersections.md` keeps
  `<a id="corners-with-unusually-many-crashes"></a>` before its renamed
  section (rendered by the site's `_render`: both ids present). The map keeps
  linking to the old fragment (bsc-implementer told not to change it), so in
  any merge order the GitHub link resolves, old standalone exports keep their
  target, and existing deep links to the old methods fragment still land.
  `MODEL_LINKS` still sends the old (and a new, if ever used) map link to the
  new methods section.
- UR-002 fixed: how-to row now says "quiet corners with more crashes than is
  typical for a corner like them".
- Test: the methods page renders the old id; the write-up holds the old anchor.
- `make check`: exit 0, 1164 passed.
- Snapshot: `/tmp/bsc-review/unusual-rename-r2/`; base commit `89e95e3`.

## Verdict, round 2 — changes required

Reviewer `bsc-reviewer-2`, loop `unusual-rename-1`. UR-002 is resolved. UR-001 still blocks.

- **UR-001 (P2, confirmed, partially resolved)** — `site/methods/risky-intersections.md:104`, `src/bike_safety_ca/site/build.py:1648–1660`, `tests/test_site.py:2117–2120`. The map retains the old GitHub URL and the write-up contains an alias for it. On the site's methods page, however, `_render` escapes the raw anchor as visible text (`&lt;a id="corners-with-unusually-many-crashes"&gt;&lt;/a&gt;`). I ran the staged renderer and parsed the resulting HTML. The new heading exists, but the parser found no element with the legacy ID. The staged substring assertion passes because it also matches escaped text. Generate a real legacy fragment target while preserving the renderer's normal HTML escaping, and assert on the parsed element or its actual tag.
- **UR-002 resolved** — `site/how-to.md:24`. The revised comparison uses “typical” for stand-out corners.

The staged renderer (using local Python Markdown 3.10.2) still rewrites both map link variants to the new methods heading. The implementer reports that `make check` passed with 1,164 tests.

## Handoff, round 3

- UR-001 (methods page) fixed: the raw `<a id>` is removed from
  `site/methods/risky-intersections.md` (the site's `_render` escapes raw
  HTML, as it should). `_render` now adds, through `LEGACY_IDS` and
  `_legacy_ids`, an empty `<span id="corners-with-unusually-many-crashes">`
  just before `<h2 id="more-crashes-than-similar-corners">`. Raw HTML is
  still escaped. The write-up's `<a id>` on GitHub is unchanged.
- Test parses the rendered methods page with `HTMLParser`: the old id is on a
  real `span` element, the new id on the `h2`; raw `<a id=` in Markdown still
  renders as `&lt;a id=`.
- `make check`: exit 0, 1164 passed.
- Snapshot: `/tmp/bsc-review/unusual-rename-r3/`; base commit `89e95e3`.

## Verdict, round 3 — accepted

Reviewer `bsc-reviewer-2`, loop `unusual-rename-1`. No blocking findings.

- **UR-001 resolved.** Parsed the staged renderer's output and found the old methods fragment on a real span immediately before the new heading. Raw Markdown HTML is still escaped. Both map link variants rewrite to the new methods heading. The map source retains the old GitHub fragment, and the write-up contains its alias.
- **UR-002 remains resolved.** The guide uses “typical” for stand-out corners.

The HTML and link probes used the staged snapshot and local Python Markdown 3.10.2. The implementer reports a passing `make check` with 1,164 tests.
