# Name the city across the line again, and stop when it cannot be named

- Status: accepted in round 2
- Next action: the user, on the merge
- Base commit: `82a37f3`; snapshot: `/tmp/bsc-review/line-names-1-r2/`
- Open findings: none
- Decisions needed from the user: the merge

## Loop

- Loop ID and round: `line-names-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-line-names`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-28T20:34:28Z`

## Handoff, round 1

- Tree: `1334658af25c866ccfc72c973673af7427402e41`
- Tier: Standard
- Intended behavior: on 2026-12-21 every city was ranked from a folder with no Census place outlines. The command only printed a note, so `shared_with` came out empty and the pages lost the neighbour's name. (1) `bike_safety_ca.model` now stops there when the city has a limit, unless `--no-neighbours` is given. (2) `bike_safety_ca.model.line_names` writes the names into copies of rankings already made, biking and walking, by `ranking.neighbours`, in a new folder, and changes no other value.
- Changed areas: `model/__main__.py`, `model/line_names.py` (new), `scripts/guide_screenshots.py` (the demo has no outlines), `docs/guide.md`, three test files.
- Verification: full `make check` passed. Run on all 22 cities' rankings: every other column is the same, and the counts of named corners equal those of the last rankings that had names, in the cities compared.
- Settled decisions (do not re-report): a corner with no city within 30 m of it keeps an empty name.
- Known limitations and out of scope: a map holds the names from when it was drawn, so maps are redrawn separately.

## Verdict, line-names-1, round 1

- Tree: 1334658af25c866ccfc72c973673af7427402e41
- LN-01 (confirmed, blocking) — `model/__main__.py:72–89`. With a city limit and an existing Census archive, `--no-neighbours` still passes the archive to ranking.rank. I captured the path in argument 8. This contradicts the option’s help and can make the demo depend on local outlines. Pass None whenever the flag is set and test the existing-archive case.
- LN-02 (confirmed, blocking) — `model/line_names.py:33–40`. The repair can lose a name that a fresh ranking assigns. Using test_line_names._places and HOME, the point (-117.6996754, 34.01) gets Westfield from ranking.neighbours. ranking.write retains the full point in GeoJSON but the CSV longitude rounds to -117.699675. The repair returned (1, 0) and left the name blank in both files. Use the matching GeoJSON point by intersection ID when available, with a documented CSV fallback when geometry is unavailable. Cover this cutoff case.
- LN-03 (confirmed, blocking) — `model/line_names.py:74`. With valid settings and the places file present, a nonexistent --ranking directory returns success and creates no output. An empty folder does the same. Fail with a message naming the input when no ranking CSV matches, so a mistaken path cannot look like a completed repair.
- Verification: Reverse diff check passed. 22 focused tests passed, with the Oakland data test deselected. I reproduced all three issues with synthetic inputs and did not inspect real rankings.
- Verdict: changes required

## Handoff, round 2

- Tree: `7807dcc56875356c5d4f0166ca01fc1fd919de8d`
- LN-01 fixed: `--no-neighbours` passes no outlines even when they are there, and says so. The test asks for all three cases (missing with the flag, present without it, present with it).
- LN-02 fixed: the repair uses the GeoJSON's point by intersection ID, and the CSV's degrees only where there is none (documented). The test uses the point you gave, with and without the GeoJSON.
- LN-03 fixed: a missing folder, or one with no ranking, stops with a message naming it. Tested for both.
- Verification: `make lint`, `make typecheck`, and `tests/test_line_names.py`, `tests/test_ranking.py`, `tests/test_walking_model.py` passed. Run again on all 22 cities: the same counts of named corners as before, no other column changed.

## Verdict, line-names-1, round 2

- Tree: 7807dcc56875356c5d4f0166ca01fc1fd919de8d
- LN-01 through LN-03 resolved. The flag suppresses available outlines, the repair uses GeoJSON points by intersection ID with the documented CSV fallback, and missing or empty ranking folders now fail explicitly. No new blocking findings.
- Verification: The reverse diff check and all six line_names tests passed. I also reversed the order of synthetic GeoJSON features for both biking and walking rankings. The 30 m cutoff case retained Westfield, and all other CSV and GeoJSON values were preserved. I did not independently rerun the 22-city comparison.
- Verdict: accepted
