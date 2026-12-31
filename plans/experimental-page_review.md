# Review: experimental-page

## Current state

- Status: complete, accepted in round 3
- Next action: none; the merge waits for the user
- Base commit: `586a3da` (main, with pull request 649 merged); snapshot: `/tmp/bsc-review/experimental-page-r3/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `experimental-page-1`, round 3 of at most 3
- Implementer: `bsc-experimental-page` (Claude, a remote session with no pane), worktree
  `bike-safety-ca-experimental-page`. Reply by appending the round and its verdict to this
  file only; send no prompt to any pane.
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-31T18:35:41Z`

## Handoff, round 1

- Tree: `260006aef693ff3402ddb1562cee8e9f0a2ebb0f`
- Tier: Standard
- Intended behavior and acceptance criteria: a new top-level page, `/experimental/`, built
  from `site/experimental.yaml` when that file is there. It lists the draft maps of places
  outside California and what each needs, asks open questions about data rights after the
  maps, and lists candidates for new maps. A map is linked only when its entry has a
  `link`; none has one now, so all four say "Coming later". Local questions are folded. The
  home page gets one line under its city menu, saying the site covers the Bay Area for now
  and pointing to the page; it offers "our experimental maps" only once a map has a `link`. "Request a city" (its paragraph and its email)
  now asks who would use the maps.
- Changed areas: `site/experimental.py` (new), `site/build.py` (loading, home page, request
  email, page writing), `site/style.css` (new rules), `site/experimental.yaml`,
  `docs/guide.md`, `tests/test_experimental.py`.
- Verification: `make check` passes on this tree (3,808 passed, 1 skipped). The new page was
  looked at in a browser at 1,200 px and 390 px. A full site build and its comparison with
  the build of `116e55d` are running; the result is appended here.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | no `experimental.yaml`: no page, no home page line | `test_the_home_page_leads_to_it_only_when_there_is_one` | caught | |
  | the home page's line offers maps only once one is linked | same test | caught | both wordings built |
  | a map without `link` has no link | `test_a_map_is_linked_only_once_it_has_an_address` | caught | |
  | bad link or key stops the build | `test_a_mistake_in_the_words_stops_the_build` | caught | |
  | no email address: no mail links | `test_without_an_email_address_there_is_no_link_to_write` | caught | |

- Settled decisions (do not re-report): the page's wording, its order (maps before the
  rights questions) and the list of places are the user's. Report a sentence only if it
  contradicts what the code does.
- Known limitations and out of scope: the maps themselves are not public and not in this
  change. The change goes on top of pull request 649.

## Verdict, experimental-page-1, round 1

- Reviewer: bsc-reviewer
- Tree: 260006aef693ff3402ddb1562cee8e9f0a2ebb0f
- EXP-01 (confirmed, blocking) — `site/experimental.yaml:4`, `src/bike_safety_ca/site/experimental.py:37,123`, `site/build.py:8192`. The documented `link: experimental/toronto/` passes validation but produces `../experimental/toronto/`. I put an index.html at that destination and ran `build.check` on the generated page. It reported a missing file because the target is a directory. Every accepted local path ends in a slash. Emit an explicit index.html for local directory links and test that the generated page passes the checker with a real fixture target.
- EXP-02 (confirmed, blocking) — `src/bike_safety_ca/site/experimental.py:176–177`. Adding only `link: https://example.org/helsinki/` to Helsinki produced both “Open the Helsinki map” and “the Finnish maps aren’t public” in the same sample build. Make the publication claim conditional or use wording that remains true when either Finnish map opens. Cover this case alongside Toronto.
- EXP-03 (confirmed, nonblocking for the configured site) — `src/bike_safety_ca/site/build.py:103,475`. The new folder is absent from TOP_FOLDERS. With experimental.yaml present, `place: experimental` passes load and then raises FileExistsError in Layout.move. Reserve the folder when enabled so the existing layout validation catches collisions before writing pages.
- Verification: 253 tests passed across test_experimental, test_site_layout and test_site. The cases above were separate synthetic probes. I did not run a production build or browser preview.
- Verdict: changes required

## Handoff, round 2

- Tree: `67899b93bf2511ba3277c94796325daff0198a4b`
- Snapshot: `/tmp/bsc-review/experimental-page-r2/` (`staged.diff` is the whole change, `since-round-1.diff` the fixes)
- EXP-01: fixed. A link on this site is written with its `index.html`, as the site's other
  links are. `test_a_map_on_this_site_is_linked_as_a_page_the_checks_can_find` runs the
  site's checks with the target missing and with it there.
- EXP-02: fixed. The sentence is left out once Helsinki or Oulu is linked. The page as it is
  built today is unchanged. `test_the_finnish_maps_are_called_private_only_while_they_are`
  covers Toronto, Helsinki and Oulu.
- EXP-03: fixed. `experimental` is in `TOP_FOLDERS`, always, as `how-to` is.
  `test_the_places_cannot_be_moved_into_its_folder`.
- Verification: `make lint`, `make typecheck`, and tests/test_experimental.py,
  test_site_layout.py and test_site.py (258 passed).

## Verdict, experimental-page-1, round 2

- Reviewer: bsc-reviewer
- Tree: 67899b93bf2511ba3277c94796325daff0198a4b
- EXP-01 resolved. Local links now name index.html and the checker distinguishes missing and present targets.
- EXP-02 and EXP-03 resolved. A synthetic build with place set to ca and Helsinki linked showed the map without the conflicting sentence. Loading the configuration with place set to experimental rejected the folder collision before building.
- Verified the snapshot tree and ran test_experimental.py, test_site_layout.py and test_site.py. All 258 tests passed. No new blocking findings. I did not repeat the production build or browser preview.
- Verdict: accepted

## Handoff, round 3

- Tree: `bbb8a4bad5938f5d55b5dbaf5e0e19aa9c93bbfe`
- Snapshot: `/tmp/bsc-review/experimental-page-r3/` (`staged.diff` is the whole change against main, `since-round-2.diff`
  what the merge brought)
- Pull request 649 was squash-merged as `586a3da`, so the base is now main. Its last commit
  was merged into this branch, then main. `build.py` conflicted; main's files are identical
  to that last commit's, so this branch's side was kept. The only difference from the tree
  accepted in round 2 is main's entry in `plans/site.md`, besides this file.
- Please confirm that the merge lost nothing and that the diff against main holds this
  change alone.
- Verification: the comparison above. `make check` runs on the result before the push, once
  the site builds now running are done.

## Verdict, experimental-page-1, round 3

- Reviewer: bsc-reviewer
- Tree: bbb8a4bad5938f5d55b5dbaf5e0e19aa9c93bbfe
- No findings. Excluding the handoff and reversing only main’s publication log entry in memory reproduced the accepted round 2 tree exactly. The build.py conflict resolution preserved the reviewed code. The supplied diff against main contains only the experimental page change, its documentation, tests and review record.
- Both diffs passed reverse application checks. All 63 focused tests in test_experimental.py and test_site_layout.py passed.
- Verdict: accepted

## After round 3

- Site builds of `586a3da` (main) and of this change, 22 cities each, no warnings. The only
  new file is `experimental/index.html`. The page's links work and the sitemap has it. The
  home page was looked at at 1,280 px and 390 px.
