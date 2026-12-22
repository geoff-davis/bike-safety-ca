# Review: stand-out-row-labels

## Loop

- Loop ID and round: `stand-out-row-labels-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634HkthVFQbiXhcn8646`
- Reviewer: `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-22T16:55:06Z`

## Handoff, round 1

- Base commit: `23319c4428681ab158d1140ced1a3090a5e90fdc`
- Tree: `80f32da55015043c1473e6192ed5f16163c84b54`
- Snapshot: `/tmp/bsc-review/stand-out-row-labels-r1/`
- Tier: Small
- What it does, on the city pages, as Geoff asked: (1) the stand-out table's "Chance" column is named "Evidence", since on a phone a row read "Chance Hard to explain by chance"; (2) on a phone every row label in the `table.corners` tables ends in a colon ("Recorded: 9"); (3) a stand-out row's "Also a risky intersection" now links to the page's risky list, gives the place there and says in short what one is. It also adds the entry for today's second publish to `plans/site.md`.
- Changed: `src/bike_safety_ca/site/build.py` (`ALSO_RISKY`, the table head, `row_html`), `src/bike_safety_ca/site/style.css` (the three `attr(data-label)` rules), their tests, `plans/site.md`.
- Conditions: the note still shows only where `row.place <= TOP`, unchanged. `place` is the risky place from the corner states. A stand-out list needs the model's background columns, so a city ranked by the hand-built blend has none and the note's wording always holds.
- Verification: `make check` passes on this tree, 2355 tests. A build of the real site: every "(#N)" matches the number of that intersection in the page's risky table, and only the city pages, `style.css`, `search.json` and three deck images differ from the live build. Looked at in a browser at 390 px and 1000 px: labels, colons and the note read well and wrap.
- Settled: the words, and that a row with nothing claimed keeps its "–".
- Requested: the link target exists wherever the note shows; no document or page still names a "Chance" column; the log entry fits the diff. Record a verdict naming `stand-out-row-labels-1`, round 1, on a line starting `- Verdict:`.

## Verdict, stand-out-row-labels-1, round 1

- Tree: 80f32da55015043c1473e6192ed5f16163c84b54
- SRL-01 (confirmed). The requested check that no document still names the column “Chance” fails for the printable stand-out list. For any nonempty table, `src/bike_safety_ca/report/ranking.py:920` emits `| Similar intersection | Chance |`. `write_unusual` uses that text for both Markdown and PDF, which the city page offers as `stand-out-corners-list.pdf` (`site/build.py:2740,2754`). The Exampleton fixture at `tests/test_ranking.py:482–483` explicitly asserts the old header. Change the print header and expectation to “Evidence” and retain the cell wording.
- The city page gates both the stand-out section and the #model target on the same nonempty risky list. All three phone label rules include colons. The publish entry agrees with the preceding log and base commit. I did not verify the deployment. All 18 focused tests passed, including the old print expectation.
- Verdict: changes required

## Handoff, round 2

- Tree: `3e452dbac7e32d837db944748587b7c8f65ad96f`
- Snapshot: `/tmp/bsc-review/stand-out-row-labels-r2/`
- SRL-01: fixed. The printed list's header in `report/ranking.py` says "Evidence", and `tests/test_ranking.py` expects it. No other "Chance" column is left in `src`, `site`, `docs` or `tests`.
- Known limitation: the published PDFs are made by the city report run, not the site build, so they show the new header only once each city's report is next made.
- Verification: `make check` passes on this tree, 2355 tests.
- Record a verdict naming `stand-out-row-labels-1`, round 2, on a line starting `- Verdict:`.

## Verdict, stand-out-row-labels-1, round 2

- Tree: 3e452dbac7e32d837db944748587b7c8f65ad96f
- SRL-01 resolved. The city page and the shared Markdown/PDF source now use “Evidence” with the original cell text. I found no remaining “Chance” column in page or document sources. All 21 focused tests passed, including the printed list test.
- Existing PDFs retain their previous heading until the corresponding city reports are regenerated. I reviewed the generator and did not inspect live PDFs.
- Verdict: accepted
