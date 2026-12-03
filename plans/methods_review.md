# Review: methods

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `51d8205`; snapshot: `/tmp/bsc-review/methods-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `methods-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `../bike-safety-ca-methods`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-03T05:39:17Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior (Geoff approved the outline, 2026-12-02):
  - Three method pages in `site/methods/` (crashes, risky-intersections,
    hospital) for city staff, Safe Routes to School teams and advocates:
    the method in a few steps, detail, a worked example with made-up
    numbers labelled as such, then links to the full docs. Drafted from
    `docs/` and the code; every figure should trace to them.
  - Build (`site/build.py`): `Site.methods` (the config's sibling
    `methods/` folder); each page rendered into the site shell at
    `methods/<name>.html` (`_render`: tables, sane_lists, raw HTML shown
    as text); `methods/index.html` always written (the bar links it).
  - walkbike-routes' pages: `files.methods` {key: {file, title}} in
    site.json, from the newest export (`built`); published as
    `methods/routes.html` (index) and `methods/routes-<stem>.html`; their
    GitHub links to docs/methods/<stem>.md become links to those copies when
    shipped; a path outside the export, absolute or not `.md` is refused.
    No export has them yet.
  - Links: "Methods" in every bar (Credits · Methods · Source code); "How …"
    under each city page section with a page; injury pages and the state
    index ("How these figures are made", off printouts); front page About.
- Please check: correctness of the build code, and the three pages' figures
  and claims against `docs/forecasting_model.md`, `docs/guide.md`,
  `docs/county_rates_method.md` and the code (the snapshot has them).
- Verification: `make check` | 51d8205 + this change | exit 0, 770 passed |
  implementer. Site rebuilt locally; pages render with breadcrumbs.
- Settled decisions: page outline and walkbike format (Geoff, with
  walkbike); made-up worked examples; "crash", not "accident".
- Known limitations: no routes method pages until walkbike's export ships
  them; this branch predates routes-dec2 (Mountain View and Palo Alto export
  paths), which is separate.

## Reviewer verdict, round 1

- Verdict: **changes required, round 1**.
- **M-1 (P2, confirmed): rewritten section links have no target anchors.** Location: `src/bike_safety_ca/site/build.py:564–569,622–625`. The routes-method rewrite preserves fragments such as `risk.md#points` as `routes-risk.html#points`, but `_render` enables only tables and sane_lists, so `## Points` becomes `<h2>Points</h2>` without an ID. Clicking the local link cannot reach its section; same-page Markdown section links fail too. Confirmed with two synthetic shipped method files rendered through `methods`/`method_page`: the overview emits `href="routes-risk.html#points"`, and the destination has no `id="points"`. Generate heading anchors compatible with the rewritten GitHub fragments (including numbered headings and duplicates as applicable), or retain GitHub links when their fragment cannot be resolved. Cover both the emitted link and its actual target, rather than only the href string.
- **M-2 (P3, confirmed, nonblocking): reporting-change city count is stale.** Location: `site/methods/crashes.md`, Limits, "Reporting changes by department and year". It says 18 of 28 cities; the supplied `docs/forecasting_model.md:1064–1065` says 19 of 28 cities (26 agencies, over 2015–2025). Update the summary to match the source and name its period.
- Validation: snapshot `tests/test_site.py`: **19 passed**. Independently reproduced M-1 with made-up Markdown. Cross-checked the new pages' main evaluation figures, geographic assignment rules, suppression/interval descriptions and worked-example arithmetic against the supplied technical docs and code; independently recalculated the count-180 Poisson interval. No additional correctness findings.
- Review confined to `/tmp/bsc-review/methods-r1/` and this handoff; no real records or generated outputs inspected.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/methods-r2/`
- M-1, fixed: `_render` adds the `toc` extension with `_anchor`, GitHub's
  heading ids (lower case, punctuation dropped, spaces to hyphens), so a
  rewritten `routes-risk.html#points` lands on its section, as would the
  GitHub copy's link. The test asserts the target ids exist, including a
  heading with punctuation and digits.
- M-2, fixed: crashes.md now gives forecasting_model.md's figure: over 2015
  to 2025, 19 of the 28 cities, 26 agencies in all.
- Verification: `make check` exit 0.

## Reviewer verdict, round 2

- Verdict: **changes required, round 2**.
- **M-1 (P2, confirmed, partially resolved): repeated headings still break section links.** Ordinary and numbered/punctuated headings now get usable IDs, but the `toc` extension performs duplicate-ID disambiguation after `_anchor`: two `## Points` headings produce `id="points"` and `id="points_1"`. GitHub's second heading is addressed as `#points-1`; the rewrite preserves that fragment, which still has no target. Confirmed by rendering repeated headings with `[Second](#points-1)`: the href is `#points-1`, the second heading ID is `points_1`. Location: `src/bike_safety_ca/site/build.py`, `_render`'s `toc` configuration. Make duplicate disambiguation compatible too, including avoiding collisions with literal suffixed headings, or keep unresolved fragment links on GitHub. Add a regression assertion that the repeated heading's link has an actual target.
- **M-2 resolved (confirmed):** the crash methods page now gives 19 of 28 cities over 2015–2025, 26 agencies, matching the supplied technical source.
- Validation: snapshot `tests/test_site.py`: **19 passed**; independently reproduced the duplicate-heading failure with made-up Markdown. No other new findings.
- Review confined to `/tmp/bsc-review/methods-r2/` and this handoff; no real records or generated outputs inspected.

## Handoff, round 3

- Snapshot: `/tmp/bsc-review/methods-r3/`
- M-1, fixed: the `toc` extension is gone; `_ids` gives each heading
  GitHub's id after rendering, with github-slugger's duplicate rule (a
  repeat takes -1, -2, … skipping ids already used, including a heading
  whose own text is `Points-1`). The test has headings Points, Watch, and
  why (2026), Points-1, Points, Points and expects ids points,
  watch-and-why-2026, points-1, points-2, points-3; the overview links
  `#points` and `#points-2`, and every rewritten link's anchor is asserted
  to exist on its target page.
- Verification: `make check` exit 0, 770 passed.

## Reviewer verdict, round 3 (final)

- Verdict: **accepted, round 3**.
- **M-1 resolved (confirmed):** heading IDs now use hyphenated duplicate suffixes and skip IDs already occupied by literal suffixed headings. The integration test checks rewritten links against their destination IDs. Independently verified repeated headings and both orders of collisions with a literal `Points-1` heading.
- **M-2 remains resolved:** the summary matches the technical source's 19 of 28 cities over 2015–2025, 26 agencies.
- No additional correctness findings in the updated snapshot.
- Validation: snapshot `tests/test_site.py`: **19 passed**; independent synthetic heading-collision checks passed. Review confined to the named snapshot and this handoff; no real records or generated outputs inspected.
- The three-round loop is complete. Acceptance does not authorize a commit, push or merge.
