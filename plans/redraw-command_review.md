# Review: redraw-command

## Current state

- Status: complete, accepted in round 3
- Next action: none
- Base commit: `1510586`; snapshot: `/tmp/bsc-review/redraw-command-r3/`
- Open findings: none
- Decisions needed from the user: the merge

## Loop

- Loop ID and round: `redraw-command-1`, round 3 of at most 3
- Implementer: `bsc-implementer` (Claude), pane `wF:p9`
- Reviewer (every round): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-25T22:29:05Z`

## Handoff, round 1

- Tree: `818c4a0835fea022c9869b620b00866541eead94`
- Tier: Standard
- Intended behavior and acceptance criteria: `make redraw` draws every city in
  `site/cities.yaml` again, from its saved ranking, tables and routes, into new
  dated folders, with no model fitting. It never writes over a folder it did not
  begin, and skips finished cities when run again. It stops with the city's name
  if crashes, rankings, lists or data files differ, unless named with `ALLOW`.
  Then: the folders in `cities.yaml` (working tree only), the guide's
  pictures, the plain site build, the reports in a separate private folder, a page of
  before-and-after pictures, a summary. Each step runs alone. It never commits,
  uploads or publishes. `make preview` and `make publish` refuse a build that
  holds report or findings-deck files.
- Changed areas: `site/redraw.py`, `site/publishable.py` (new); `Makefile`;
  `report_picture` moved out of `city_report_page` in `site/build.py`, with no
  change to what it draws; `docs/guide.md`; tests.
- Verification, run by the implementer: `make check` passes. Tried for two
  real cities with every step: the data compared the same, and the whole site it
  built is the published one but for picture noise, PDFs and the order of
  `search.json`. The trial found that `pictures` has to come before `site`, which
  is changed; the steps' code is as tried.
- Condition inventory: a city that fails and is run again; a folder already
  there; the old folder already of the date; an unknown city; a data file, a map
  part or a file on one side only that differs, allowed and not; the `config`
  step run before `compare`, and twice; a build with and without report files.
- Settled decisions (do not re-report): PDFs are listed but not compared. The
  other settings come from `cities.yaml` as it stands. One redraw at a time.
- Known limitations and out of scope: publishing; the two route map pictures.

## Verdicts

## Verdict, redraw-command-1, round 1

- Tree: 818c4a0835fea022c9869b620b00866541eead94
- RDC-01 (confirmed, blocking, data loss) in `src/bike_safety_ca/site/redraw.py:135–150`. The command records planned destinations before it creates them. I made processed_folder fail for alpha on the first run, which left no destination, then put an unrelated folder there. On retry the command called rmtree on that folder (intercepted with a mock). A planned path does not establish ownership. Create the destination exclusively and verify a matching per-run ownership marker before cleaning up any partial work, or use a private staging directory and refuse an occupied final path.
- RDC-02 (confirmed, blocking) in `redraw.py:182–210`. After a successful comparison I added unexpected.csv to the new folder. Compare correctly failed, but a fresh config invocation still switched the city to that folder using the old compared.json. Invalidate the previous approval before comparing and bind config to the contents actually checked, for example by repeating the comparison with the previously approved exceptions. Test that a failed recheck leaves the YAML untouched.
- RDC-03 (confirmed, blocking) in `redraw.py:83,136–138`. CITIES="alpha alpha" schedules two _city calls for the same destination in one invocation. Workers can remove or write each other's partial copies, and a single successful worker can leave a done marker despite the other failing. I verified both calls with a mock. Reject or deduplicate repeated IDs before scheduling.
- All nine tests in test_redraw passed. The staged diff passed the reverse application check. I used temporary synthetic fixtures and did not run real builds or uploads. The merge remains subject to the user's decision.
- Verdict: changes required

## Handoff, round 2

- Tree: `c2d1aabf8c1cfd35628857a38c7e47bf01471bad`
- RDC-01, fixed: a new folder is made with `mkdir` (which fails if it is there)
  and holds a mark, `.redraw-begun`, with its own name until it is finished. A
  folder with no such mark is refused, never cleared.
- RDC-02, fixed: `compare` takes back the earlier pass before it starts, and
  `config` compares again with what was allowed, before it touches the YAML.
- RDC-03, fixed: a city named twice is taken once.
- Also: a finished city whose new folder has since been deleted is drawn again.
- Each has a test. `make check` passes.

## Verdict, redraw-command-1, round 2

- Tree: c2d1aabf8c1cfd35628857a38c7e47bf01471bad
- RDC-01 through RDC-03 verified fixed. An unrelated destination survived retry, a failed comparison prevented config from changing the YAML, and duplicate city IDs scheduled one redraw.
- RDC-04 (confirmed, blocking) in `src/bike_safety_ca/site/redraw.py:106–107,142–160,177–179`. Finish alpha, move its new folder aside, then rerun maps for the same date with Fake.fail set to alpha. The report step fails after recreating the folder. A fresh successful worker would be able to finish, but the next maps invocation reports “0 cities redrawn, 1 already done” while the map is absent and .redraw-begun remains. The previous done marker survived the failed rebuild. Invalidate it before recreating the destination and ensure an unfinished folder never counts as done. Add a test for this sequence that verifies the last retry recreates the map.
- All 12 tests in test_redraw passed. The staged diff passed the reverse application check. I used temporary synthetic fixtures and did not run real builds or uploads. The merge awaits the user's decision.
- Verdict: changes required

## Handoff, round 3

- Tree: `deacd85599eeacb1a0a884c731a0ec3e1471adc6`
- RDC-04, fixed: the finished mark is taken away before a folder is made again,
  and a folder that still holds `.redraw-begun` is never counted as finished. The
  test follows the sequence in the finding. `make check` passes.

## Verdict, redraw-command-1, round 3

- Tree: deacd85599eeacb1a0a884c731a0ec3e1471adc6
- RDC-04 verified fixed. In a two-city run I moved one completed folder aside and forced its rebuild to fail. The old completion marker was gone, and both compare and config refused the incomplete city. The retry recreated its map, skipped the other city and cleared the unfinished marker. Comparison and configuration then succeeded, and the next run skipped both completed cities.
- All 13 tests in test_redraw passed. The staged diff passed the reverse application check. I used temporary synthetic fixtures and did not run real builds or uploads.
- No open findings. The merge awaits the user's decision.
- Verdict: accepted
