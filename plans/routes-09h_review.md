# Review: routes-09h

## Current state

- Status: complete (accepted, round 1)
- Next action: merge
- Base commit: `c7fe6a2`; snapshot: `/tmp/bsc-review/routes-09h-r1/`
- Open findings: none yet
- Decisions needed from the user: none (Geoff approved the switch in chat)

## Loop

- Loop ID and round: `routes-09h-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `../bike-safety-ca-routes-09h`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-11T03:29:45Z`

## Handoff, round 1

- Tree: `b7538066765322f9fbb596186fd121b1a54ba69a`
- Tier: Small
- Intended behavior and acceptance criteria:
  - Point every route study in `site/cities.yaml` at walkbike-routes' 2026-12-09h exports.
  - Nine move from `_2026-12-08e/site`: Berkeley, Cupertino, Menlo Park, Oakland, Palo Alto, Redwood City, SF stations, San Mateo, Sunnyvale. Los Altos (2) and Mountain View (2) were already on 09h.
  - Geoff approved this in chat. walkbike-implementer reports all 14 of its 09h studies done. They carry walkbike #180 (crosswalk routes) and #182 (crosswalk nodes kept by the importer), with routes worked out again.
  - The 09h exports already carry the naming and wording fixes behind bsc #219, #222 and #227, so the PR closes those.
- Changed areas: `site/cities.yaml`, 9 path lines, nothing else. The consumer is the site build (`bike_safety_ca.site`), which reads `site.json` and `map.html` from each folder.
- Verification:
  - `make check` | base `c7fe6a2` + staged | 1545 passed | slow tests deselected | bsc-implementer.
  - A full local site build with these paths, into a temporary folder (deleted after): exit 0, 1.5 min. The config was a scratch copy with the per-city `config:` paths made absolute, so they pointed at the main checkout's data.
  - The built pages were searched for the reported text:
    - #227: `(drop-off)` is in no file. "level 4 of 4" now reads "very high traffic stress for cycling (level 4 of 4: suits only the most confident adults)", in 227 files.
    - #219: Oakland's city page names "Foothill Boulevard near 42nd Avenue" once. On the Fremont High map it is S2 alone (one priority, listed under three modes). SF has no priority labelled a bare "Mission Street".
    - #222: the Los Altos city page and the downtown map both read "North San Antonio Road: San Antonio Road to Main Street" and "Pepper Drive, South San Antonio Road and Whitney Street".
  - The reviewer may not open the exports or the build (output and data rule). These results are the implementer's.
- Condition inventory: none (configuration only).
- Settled decisions (do not re-report): Mountain View Caltrain (`mountain_view_caltrain_2026-12-09h`) is not added; that would add a study, which is out of scope. Publishing waits for Geoff.
- Known limitations and out of scope: walkbike reports priority places mostly within a few percent of 09f; Berkeley, Oakland and Palo Alto shift most (Berkeley's top 5 changed). Those are model results, not bugs here.

## Verdict, routes-09h-1, round 1

Accepted for routes-09h-1, round 1.

Verified that the nine path edits change only the export suffix and that all 13 configured route studies across 11 cities now point to 2026-12-09h. The four paths already on 09h keep their studies, and the staged YAML adds no study. All 116 site tests passed on the snapshot. For the real exports, I relied on the implementer's successful site build and checks for #219, #222 and #227.
