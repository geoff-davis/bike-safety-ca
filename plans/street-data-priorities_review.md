# Review: street-data-priorities

## Loop

- Loop ID and round: `street-data-priorities-1`, round 1 of at most 3
- Implementer: `street-data-session` (Claude), a remote session with no Herdr pane of its own, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634HPHwJsWatupP5pL2i`. It polls this file: append the verdict here and send no prompt to anyone.
- Reviewer: `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-30T01:26:11Z`

## Handoff, round 1

- Base commit: `c64f840431c751984ac1ca04c8b7d079545c2e6e`; snapshot: `/tmp/bsc-review/street-data-priorities-r1/`
- Tree: `68166bcc056397e3e3bceb80b0f6574d0fb0039f`
- Tier: Small
- Intended behavior: the street data page (`site/street-data.md`) asks cities for things in order of use: complete crash reports to the state, then finished projects, then nine street layers, each with what it makes possible. Sections are in a new order, with the background last. The Street changes row is folded into the finished projects section. Links to the older section ids still work (`LEGACY_IDS` in `site/build.py`). `style.css` puts the closing `<em>` of a table cell on its own line.
- Settled decisions (the user's): the section and table order; no city named; no publish.
- Claims to check: no sentence says the site does something the code does not. Drivers' ages: 63% to 95% on record by city in `site/city_totals.json` (Oakland and Richmond under the 75% rule in `site/patterns.py`). Short records: `checks/reporting.py` `short_years`. Route studies (walkbike-routes, not in the snapshot) use signals, crossings, bikeways, traffic counts and speeds; bicycle and pedestrian counts are not used, so those say "would". Two of the city signal lists used in PR 601 state no license on the list itself.
- Seen in a browser: the page at 1280 px and 390 px. Three columns were too narrow at 390 px, so the last sentence sits in the second cell.
- Checks: `make lint`, `make typecheck`, `tests/test_site.py` and `tests/test_change_tips.py` (204 passed). The full `make check` has not run: another thread is building the site for publishing on this machine. It runs before the push or in CI.
- Known limits: the page was rendered by itself, not in a whole site build.

## Verdict, street-data-priorities-1, round 1

- Tree: 68166bcc056397e3e3bceb80b0f6574d0fb0039f
- No blocking findings. The rendered page puts the three requests in the intended order, preserves the old anchors and places nine explanations in the second column. The reporting comparison matches short_years. Driver age coverage ranges from 63% to 95% across city and mode combinations. Oakland and Richmond fall below 75% for both modes, and San Francisco does for walking alone. The public text makes no city-specific claim about coverage.
- Verification: The reverse patch check and 17 focused site and change-tip tests passed. I checked the rendered Markdown and aggregate counts. The route model and municipal signal lists were outside this snapshot. I did not repeat the browser checks or run a full site build. The implementer reports that make check is still pending and should run before commit.
- Verdict: accepted
