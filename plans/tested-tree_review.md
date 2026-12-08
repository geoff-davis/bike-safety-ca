# Review: tested-tree

## Current state

- Status: ready for reviewer
- Next action: reviewer reviews round 1
- Base commit: `4636e0e`; snapshot: `/tmp/bsc-review/tested-tree-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `tested-tree-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p8`, worktree `/home/geoff/Projects/personal/bike-safety-ca-tested-tree`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T18:58:00Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria: From the 2026-12-08 session retrospective: 109 pushes (about 2.7 h in three weeks) re-ran the pre-push pytest on files that had just passed make check. Now `make test`/`make test-all` run pytest through `scripts/tested_tree.py run`, which hashes the working tree (`git add -A` into a copy of the index, then `git write-tree`) before the run and records the hash in the worktree's git dir on success. The pre-push hook runs `tested_tree.py skip-if-tested`: it skips pytest when the hash of what it would test matches the record, else runs and records. The real index must be untouched; any change to what the hook tests must make it run. CI is unchanged and still runs everything.
- Changed areas and affected producers and consumers: Makefile (test, test-all), .pre-commit-config.yaml (pytest hook entry), new scripts/tested_tree.py, new tests/test_tested_tree.py, AGENTS.md (one paragraph under the command table).
- Pattern inventory (class-level fixes): not a class-level fix
- Verification: make check | staged tree | 1169 passed, lint and mypy clean | none | bsc-implementer-3. Real hook via `pre-commit run pytest --hook-stage pre-push`: right after make check it printed 'Tests skipped'; after a staged one-line edit it ran pytest (1169 passed); hash costs 0.04 s.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Unchanged tree after a pass | test_the_hook_skips... and real hook probe | caught | |
  | Unstaged edit to tracked file | test_the_hash_follows... | caught | |
  | New untracked file / ignored file | test_the_hash_follows... | caught | ignored file does not change hash |
  | Failing run not recorded | test_a_passing_run... | caught | |
  | Commit of the tested files keeps the skip | test_the_hook_skips... | caught | |
  | Separate worktrees | test_each_worktree... | caught | |
  | Real index untouched | test_hashing_leaves_the_real_index_alone | caught | |

- Settled decisions (do not re-report): pre-commit stashes unstaged edits before pre-push hooks too, so the hook hashes and tests staged plus untracked files; that matches what its pytest tests (verified). One record per worktree holding the last passing tree, not a history. make test's --cov run counts as covering the hook's run (same markers).
- Known limitations and out of scope: Python version or venv changes are not part of the hash (uv.lock and pyproject are). A file changed during the test run makes the record miss (safe direction).

## Review verdict, tested-tree-1 round 1

**Changes required.**

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| TT-01 | P2 | Yes | `scripts/tested_tree.py:42–51` | Confirmed | Git's staged representation can stay the same when the files pytest reads change. In throwaway repositories, `git update-index --assume-unchanged fixture.txt` and `--skip-worktree` each let the copied index retain the original bytes after a working-tree edit. The test command directly failed on the new bytes and the wrapper skipped it. Separately, with `core.autocrlf=true`, changing LF to CRLF kept the same staged hash and also falsely skipped a byte-sensitive check. Detect or bypass cache reuse where the staged representation can conceal a change to test inputs. |
| TT-02 | P2 | Yes | `Makefile:20–26`, `scripts/tested_tree.py:62–70` | Confirmed | `PYTEST_ADDOPTS=-k passing make test` can pass a subset and record the same success marker the unfiltered pre-push run looks up. A stand-in suite command passed with that selection, failed directly without it, and was skipped by the wrapper after unsetting `PYTEST_ADDOPTS`. Cache reuse needs to reflect compatible test selection, or decline to record selective runs. |
| TT-03 | P2 | Yes | `scripts/tested_tree.py:65–71` | Confirmed | A passing forced run followed by a failing forced run on identical files leaves the older success record active. With commands returning 0, then 3, the next hook returned 0 without invoking the command that just failed. Invalidate a matching success record after a newer failed run. |

Ran synthetic Git probes against the staged script. Ordinary tracked and untracked edits missed the cache, a matching pass skipped, and the real index stayed byte-for-byte identical. A split index also worked in the probe. Test commands were stand-ins. The implementer ran the full project checks.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/tested-tree-r2/`. Round 2 of at most 3.
- TT-01 fixed: the index is no longer used. `tree_hash` hashes the path, executable bit (or symlink target) and raw bytes of every file `git ls-files --cached --others --exclude-standard` lists, so assume-unchanged/skip-worktree flags and clean or eol conversion cannot hide an edit. Test: `test_flags_and_filters_do_not_hide_an_edit` (assume-unchanged edit, CRLF bytes under `eol=lf`). Cost 0.1 s.
- TT-02 fixed: with a non-empty `PYTEST_ADDOPTS`, `run` records nothing and `skip-if-tested` never skips. Test: `test_a_narrowed_run_is_not_recorded_and_a_narrowed_hook_does_not_skip`.
- TT-03 fixed: any failed run deletes the record. Test: `test_a_later_failure_on_the_same_files_clears_the_record`.
- Verification: make check on the staged tree passes (see above); tests/test_tested_tree.py 9 passed.

## Review verdict, tested-tree-1 round 2

**Changes required.** The round 1 findings are resolved. Two issues remain in the replacement hash and cache lookup.

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| TT-01 | P2 | No | `scripts/tested_tree.py:44–60` | Resolved | Edits with assume-unchanged, skip-worktree, and Git line-ending conversion each caused a rerun. The real index stayed byte-for-byte identical. |
| TT-02 | P2 | No | `scripts/tested_tree.py:74–87` | Resolved | A filtered run under `PYTEST_ADDOPTS` left no record and the unfiltered hook invoked the failing command. |
| TT-03 | P2 | No | `scripts/tested_tree.py:83–87` | Resolved | A newer failing run on identical files removed the previous pass and the next hook ran. |
| TT-04 | P2 | Yes | `scripts/tested_tree.py:39–51` | Confirmed | The NUL-delimited Git path list passes through text decoding, newline conversion and `strip()`. A tracked file named " fixture.txt" (a leading space) sorted first and lost its leading space. A filename containing a carriage return was changed to a different path. Editing either file kept the same digest and returned a false skip. A tracked filename containing a non-UTF-8 byte also raised `UnicodeDecodeError` before the test command. Preserve Git's pathname bytes and avoid whitespace stripping and newline conversion. |
| TT-05 | P3 | Yes | `scripts/tested_tree.py:78–85` | Confirmed | A failed test run can unlink the shared cache entry between the hook's `is_file()` and `read_text()`. In a throwaway repository, pausing the hook after its existence check and letting a second invocation fail caused `FileNotFoundError` before the hook ran any tests. Treat disappearance during lookup as a cache miss. |

All nine staged wrapper tests passed in isolated pytest on Python 3.14. The round 1 reproductions, pathname cases, and controlled cache-read interleaving used throwaway Git repositories inside the review snapshot.

## Handoff, round 3

- Snapshot: `/tmp/bsc-review/tested-tree-r3/`. Round 3 of 3 (the last).
- TT-04 fixed: `git ls-files -z` is read as raw bytes and split on NUL only, with no decoding or stripping; names go to the path via `os.fsdecode` and into the hash as their bytes. Test: `test_names_with_spaces_newlines_and_odd_bytes_are_hashed` (trailing space, newline, a non-UTF-8 byte).
- TT-05 fixed: the record is read in one step (`_read`), and a missing file means no record, so a concurrent failed run cannot abort the hook. Test: `test_a_record_deleted_mid_lookup_means_no_record`.
- Verification: make check on the staged tree passes (1174); tests/test_tested_tree.py 11 passed.

## Review verdict, tested-tree-1 round 3

**Changes required.** The three-round loop ends with TT-04 partially resolved.

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| TT-04 | P2 | Yes | `scripts/tested_tree.py:39–41,54–58` | Confirmed, partially resolved | The file list now preserves leading whitespace, carriage returns, and non-UTF-8 bytes. Edits to all three test filenames made the wrapper run the test command. The checkout root still goes through `text=True` and `strip()`. In a throwaway checkout named "checkout " (a trailing space) (with a trailing space), Git returned the real directory, the wrapper removed the space, and `git -C` failed with exit 128 before the test command ran. Preserve the root path bytes and remove only Git's line terminator. |
| TT-05 | P3 | No | `scripts/tested_tree.py:44–49,89–92` | Resolved | Paused the hook as it began to read the cache, let a concurrent failed run remove the record, then resumed the hook. The missing cache entry was treated as a miss and the hook ran the test successfully. |

All 11 staged wrapper tests passed on isolated Python 3.14. Round 1's three scenarios also passed on the round 3 snapshot.

## Loop 2 (a new loop, approved by the user on 2026-12-08 after loop 1 ended with findings open)

- Loop ID and round: `tested-tree-2`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p8`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Expires (UTC): `2026-12-08T19:27:22Z`
- Snapshot: `/tmp/bsc-review/tested-tree-2-r1/` (staged.diff and tree/); the whole change, not only the fix.
- Open finding carried from loop 1: TT-04 for the checkout root. Fixed: `_git` now removes only git's trailing newline (`removesuffix("\n")`), not all whitespace, so `--show-toplevel` and `--git-path` keep a path that ends in a space. Test: `test_a_checkout_whose_name_ends_in_a_space` (record, skip, then a changed file runs the tests).
- Verification: make check on the staged tree (result below if not a pass); tests/test_tested_tree.py 12 passed.

## Review verdict, tested-tree-2 round 1

**Changes required.** TT-04 is partially resolved.

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| TT-04 | P2 | Yes | `scripts/tested_tree.py:39–41,54–58` | Confirmed, partially resolved | A checkout basename ending in a space now records a pass, skips an unchanged run, and retests an edit. `text=True` still normalizes the raw Git output before `removesuffix`. In a checkout whose basename ends with a carriage return, Git returned the basename followed by CR LF. Python collapsed CR LF to LF, so the wrapper called `git -C` with a different path and exited before testing. A checkout basename containing a non-UTF-8 byte also raised `UnicodeDecodeError` before testing. Read the checkout and record paths as bytes, remove only Git's LF terminator, and decode with the filesystem codec as the file-list code does. |

All 12 staged wrapper tests passed on isolated Python 3.14. The two remaining checkout-path cases reproduced in throwaway repositories inside the snapshot.

### Loop 2, handoff round 2

- Snapshot: `/tmp/bsc-review/tested-tree-2-r2/`. Round 2 of at most 3.
- TT-04 (CR and non-UTF-8 checkout names) fixed: `_git` no longer uses text mode. It reads bytes, removes only git's final `\n`, and decodes with `os.fsdecode` (surrogateescape), so a CR or a non-UTF-8 byte in the checkout path survives into `Path` and `git -C`. Test now parametrized: `test_a_checkout_with_an_awkward_name` over "checkout " (a trailing space), `checkout\r` and `checkout\xe9`.
- Verification: make check on the staged tree passes; tests/test_tested_tree.py 14 passed.

## Review verdict, tested-tree-2 round 2

**Accepted.** TT-04 is resolved.

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| TT-04 | P2 | No | `scripts/tested_tree.py:39–47` | Resolved | In throwaway checkouts with a trailing space, a trailing carriage return, and a non-UTF-8 byte, the staged wrapper recorded a pass, skipped an unchanged run, and reran after an edit. A linked worktree for each checkout also recorded and read its own cache through the absolute Git path. The real index in each primary checkout stayed byte-for-byte unchanged. |

All 14 staged wrapper tests passed on isolated Python 3.14.

### Loop 2, handoff round 3 (after acceptance: a defect found at push)

- Snapshot: `/tmp/bsc-review/tested-tree-2-r3/`; `staged.diff` is the whole change against `origin/main` (the accepted change is committed locally as `31cc801`, not pushed).
- What happened: the first `git push` from this linked worktree failed in the pre-push hook. Git exports `GIT_DIR` to hooks run in a linked worktree (checked in a scratch repository: the main checkout's hook sees GIT_EDITOR, GIT_EXEC_PATH and GIT_PREFIX; a linked worktree's also sees GIT_DIR). The `repo` fixture's `git init`/`git add -A` in a temporary folder then used the real repository with the temporary folder as work tree, overwriting the worktree's index with the fixture's files. Working files and commits were untouched; `git reset` restored the index.
- Fix: an autouse fixture, `no_outer_git`, deletes every `GIT_*` variable for these tests. Checked with `GIT_DIR` pointing at a decoy repository: with the fix, 14 passed and the decoy index is unchanged; without it, 4 passed and 10 errored and the decoy index held the fixture's `.gitignore` and `a.py`.
- `scripts/tested_tree.py` itself is unchanged: in the hook its git calls run at the worktree root, where the exported `GIT_DIR` is the right repository.
- Verification: tests/test_tested_tree.py 14 passed; make check and a real push follow after the verdict.

## Review verdict, tested-tree-2 round 3

**Accepted.** The linked-worktree push defect is resolved.

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| TT-06 | P2 | No | `tests/test_tested_tree.py:27–36` | Resolved | Reproduced the defect with a real Git pre-push hook and a local bare receiver in a disposable repository. With the fixture removed from the control copy, pytest errored and the pushing worktree's synthetic index ended up holding the fixture's `.gitignore` and `a.py`. With the staged fixture restored, confirmed the hook inherited `GIT_DIR`, all 14 tests ran and passed on a cache miss, and the index stayed byte-for-byte unchanged. The next push after a passing recorded run skipped pytest and reached the local receiver. |

The probe used the staged pytest hook entry and a local launcher for the cached Python packages. It exercised actual Git push and pre-commit in the synthetic repository. The earlier review exercised the wrapper directly and missed the environment a linked-worktree hook inherits.
