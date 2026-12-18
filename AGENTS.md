# Notes for coding agents

`CLAUDE.md` imports this file; edit here only.

## Setup and branches

`uv sync --locked`, then `make hooks` once per clone (commit and push hooks).
Work on a branch and merge through a pull request: the hooks refuse commits to
`main`, and `main` on GitHub requires the CI checks `quality` and
`test (3.15)`. Those are matched by job name, so renaming a CI job or
changing the Python matrix needs a branch-protection update too. The project
runs on Python 3.15 alone, pinned in `.python-version`.

| Task | Command |
| --- | --- |
| Format the files you touched | `make format FILES="path ..."` |
| Lint, format check, notebook check | `make lint` |
| Type check | `make typecheck` |
| Tests without the slow ones | `make test` |
| Every test (as CI runs them) | `make test-all` |
| Everything before a commit | `make check` |

A passing `make test` (so `make check`) records the files it tested, and the
pre-push hook skips the tests when the files it would test are the same
(`scripts/tested_tree.py`). The hook tests the staged files and untracked ones
(pre-commit sets unstaged edits aside), so committing what `make check` passed
skips them, and any other change runs them. CI runs every test regardless.

Use `scripts/gh` in place of `gh`: it runs as the `geoff-davis` account,
whichever account gh has active. Once the user has said to merge a pull request,
run `uv run --locked python scripts/merge_when_green.py <PR> --head <SHA>` from
the main checkout, in the background, in place of a polling loop, with the
commit you pushed as `<SHA>` (required). It acts only on this repository's
pull requests into `main` from its own branches, opened by `geoff-davis` or
Dependabot, whatever folder it runs in. It merges only a change that was
reviewed (the pull request's body has the line
`Review: plans/<task>_review.md`, and that file's last verdict accepts the
snapshot whose `Tree:` the round recorded) or is exempt (every changed file on
the exempt list in "Review" below, or Dependabot's). It merges only the head
commit CI passed, with `quality` and `test (3.15)` each passing once in the
latest CI run and no check skipped or failed, and only with `main` in it. It
stops if the head becomes any commit but that one or GitHub's own update of it
from main, stops on a check that did not pass or a conflict, and deletes the
remote branch once GitHub reads the pull request as merged. It never touches the
local side: then remove your worktree and branch yourself (`git worktree remove`
deletes ignored files in it too).

## Before every commit

1. Run `make format FILES="..."` on every touched Python file and restage
   it, then `make check` (lint, types, tests). Do not commit while the hooks
   fail, and do not use `--no-verify`.
2. Get a review from Codex (see "Review" below) of the staged change, unless
   every staged file is on the exempt list there.
3. Test each finding before acting on it. Fix what is confirmed, or say in
   the commit report what was left and why.
4. Then commit.

## Review: Claude implements, Codex reviews

The user authorizes direct review requests and replies through Herdr; no
manual relay is needed.

Once the user has asked for a change, an accepted review of it is the go-ahead
to commit it, push it, open its pull request, merge it once CI passes (with
`scripts/merge_when_green.py`, in the background), and then remove its local
worktree and branch (the script deletes only the remote branch). A change exempt from review goes ahead on the same terms once its
checks pass, without a verdict. Give the merge script the commit that was
pushed, made from the accepted snapshot (or, for an exempt change, from the
files that passed the checks), as `--head <SHA>`: it stops if the pull
request's head becomes any other commit than that one or GitHub's exact clean
update of it from main, so nothing pushed after the review is merged. A
reviewed change's pull request body carries `Review: plans/<task>_review.md` on
a line of its own; an exempt change's carries none. Tell the
user what was merged. Still ask first:

- before publishing the site, or anything else that leaves the repository;
- before changing repository settings, such as `main`'s branch protection;
- when the staged files of a reviewed change differ from the snapshot the
  reviewer accepted, other than the handoff file's own record;
- for work the user asked only to look into, plan or show, and when the user
  has said to wait;
- before pushing to `main` directly or force-pushing a branch someone else uses.

This approval stands for every change the user has asked for. It needs no word
relayed from another agent and no agreed merge order. When several pull
requests are accepted at once, each implementer starts the merge script for
its own as soon as its review is accepted, without waiting for the others.
When a script sees its pull request behind `main`, because another merged
first, it asks GitHub to update the branch, and once GitHub has taken the
request it only waits at that head for the updated head's CI run. Each merge
of another pull request after that can put the updated head behind again, so
one pull request can need several updates while others merge, at a CI run
each. Give the script `--timeout-min 120` or more when several are waiting. A
merge or update request GitHub refuses (`main` moved since the script's last
look, say) is not a stop: the script prints why, looks again and sends
whatever that look calls for, and stops only after five refusals in a row with
no request going through. A pull request the user has said to hold is left
alone until the user releases it. When a script stops, tell the user why it
stopped, and do not merge that pull request by hand.

Live agent names, in the bike-safety-ca workspace: two reviewers (Codex),
`bsc-reviewer` and `bsc-reviewer-2`, and any number of implementers (Claude),
`bsc-implementer`, `bsc-implementer-2`, `bsc-implementer-3` and so on. A new
Claude takes the lowest free number (`herdr agent rename <pane> <name>`).
Before each send check `HERDR_ENV=1` and `herdr agent list` (name, agent kind,
repository, pane); names are cleared when an agent exits, so rename after a
restart. If identity is unclear, ask.

Several implementers at once:

- Each works in its own worktree and branch
  (`git worktree add ../bike-safety-ca-<task> -b <task> origin/main`), never
  in another's checkout, so staged changes do not mix. `data/` and `output/`
  stay in the main checkout; point commands at them by path.
- Task names are unique, so handoff files and snapshot paths never collide.
- Each reviewer takes one request at a time, enforced by its own lock file:
  `/tmp/bsc-review/reviewer.lock` for `bsc-reviewer`,
  `/tmp/bsc-review/reviewer-2.lock` for `bsc-reviewer-2`. Seeing a reviewer
  idle is not enough: two implementers can both see it idle, and Herdr
  accepts prompts to a working agent. The 60-minute loop clock starts when
  the request is sent.
- Every round of a loop goes to the same reviewer, which the handoff names.
- The handoff names the requesting implementer and pane, and the reviewer
  replies to that name only.

Exempt from review, decided by the paths and not by how the change feels:
`docs/**` and `*.md` other than `AGENTS.md` and `CLAUDE.md`, `uv.lock` alone,
and Dependabot pull requests with green CI.

### What the reviewer may see

Only the snapshot of the staged files the implementer prepares, and the
staged diff. Never anything under `data/` or `output/`, never `.env`, never a
crash, party or victim record, and nothing from `../gis` or the archive
clone. If a diff quotes text from a real record, replace it with a made-up
example first. The reviewer's pane runs in this repository, so this is a
rule the reviewer keeps: it does not open files outside the snapshot.

### When implementing

- Make the snapshot outside the repository:

  ```bash
  R=/tmp/bsc-review/<task>-r<round>   # <task> is unique across implementers
  mkdir -p "$R" && git diff --cached > "$R/staged.diff"
  git checkout-index --all --prefix="$R/tree/"   # the staged files, not HEAD
  git write-tree   # the snapshot's tree, for the handoff's Tree: line
  ```

- Write the handoff to `plans/<task>_review.md` in your worktree from
  `plans/review-handoff.md`, naming yourself as the implementer: base
  commit, snapshot path, `Tree: <git write-tree output>` (the merge script
  checks the pushed commit against the tree of the round accepted, the handoff
  file itself aside, so stage every other file before taking it), what the
  change is meant to do, checks run, settled decisions. The record is committed with
  the change, so it holds no record data either.
- Take a reviewer's lock. Creating the file with `noclobber` (O_EXCL)
  succeeds for exactly one implementer; `mkdir` is not used because it let
  several contenders win inside the agent sandbox (tested 2026-11-22). For a
  new loop take whichever reviewer is free, `bsc-reviewer` first; for a later
  round take the lock of the reviewer the handoff names.

  ```bash
  # A reviewer can still be working after its last requester released the lock:
  # take its lock, then check it is idle or done, and if not let go and try the next.
  ready() { herdr agent list | python3 -c 'import json, sys
  s = {a.get("name"): a["agent_status"] for a in json.load(sys.stdin)["result"]["agents"]}
  sys.exit(s.get(sys.argv[1]) not in ("idle", "done"))' "$1"; }
  mkdir -p /tmp/bsc-review; RV=""
  for n in "" -2; do   # bsc-reviewer, then bsc-reviewer-2
      L=/tmp/bsc-review/reviewer$n.lock
      if ( set -o noclobber; echo "<your name> <task> $(date -u +%FT%TZ)" > "$L" ) 2>/dev/null; then
          ready bsc-reviewer$n && { RV=bsc-reviewer$n; break; }
          rm "$L"   # the lock just taken, so never another's
      fi
  done
  [ -n "$RV" ] && echo "taken: $RV ($L)" || echo "none free: $(cat /tmp/bsc-review/*.lock 2>/dev/null)"
  ```

  For a later round, loop over that reviewer's suffix alone (`""` or `-2`). If
  the lock you need is held, try again every minute or two. Never remove
  another implementer's lock; if it is more than 60 minutes old or its holder
  is not in `herdr agent list`, tell the user.
- Holding the lock (the command above has checked that its reviewer is idle
  or done), name the reviewer in the handoff, then `herdr agent prompt "$RV"
  "<absolute handoff path, snapshot path, round, your name>"`, without
  `--wait`.
- Poll the handoff file about once a minute for a verdict naming this
  round, until the loop's expiry. Agent states are hints only. If the
  reviewer is blocked or settles with no verdict, look with
  `herdr agent read "$RV"`; do not resend. At expiry tell the user.
- Keep the lock until the reviewer has appended its verdict for your round,
  then release it, also at expiry or if you abandon the request:
  `[ "$(cut -d' ' -f1 "$L")" = "<your name>" ] && rm "$L"`. Take it again
  for the next round.
- A change to the crash map page (`src/bike_safety_ca/report/movement_map.html`
  and what it draws) is looked at in a browser before round 1: at phone width
  (390 px), in print preview, and opened from a shared link to a crash. The
  handoff says what was seen. Those three cases produced most of the findings
  that came back round after round in the long map loops.
- `/tmp` is a 16 GB RAM disk shared by every agent on the machine. To look at a
  page in a browser or take a screenshot, use `site.build.thumbnail` or
  `hospital.pdf.print_url`. A new Chrome launch goes inside a
  `tempfile.TemporaryDirectory` with `env=pdf.chrome_env(folder)`. Never leave
  a Chrome profile or a `mkdtemp` folder behind. Build a site to look at into a
  temporary folder and delete it when done, rather than keeping copies of
  whole builds in the scratchpad.
- When the loop ends (accepted, abandoned or at expiry), delete your
  snapshots: `rm -rf /tmp/bsc-review/<task>-r*`.
- Answer findings by changing the staged files and sending the next round
  with a new snapshot. Round 1 needs a passing `make check`. A later round
  needs `make lint`, `make typecheck` and the test files that cover the change,
  named in the handoff; the full `make check` runs again before the commit.

### When reviewing

- Before starting, check that your own lock file names the requesting
  implementer: `/tmp/bsc-review/reviewer.lock` if you are `bsc-reviewer`,
  `/tmp/bsc-review/reviewer-2.lock` if you are `bsc-reviewer-2`. If it names someone else or is missing, reply to
  the requester that it does not hold the lock, and do nothing more.
- Work only in the snapshot named in the prompt. Read-only: never edit,
  stage, stash or reset the implementer's tree. The one file written outside
  the snapshot is the handoff file named in the prompt, appended to only.
- Report correctness bugs, each with a stable ID, location, the concrete
  failing case and whether it is confirmed or suspected. A finding blocks
  only if it breaks the change's stated purpose or causes a regression.
- Append the round and a verdict (accepted or changes required, naming the
  round) to the handoff file, send one prompt to the implementer the handoff
  names (not whichever Claude is focused), then delete the snapshot.

### Limits

Three rounds per loop and 60 minutes, both written in the handoff. No
acknowledgement messages. A blocked approval dialog goes to the user. Stop and
tell the user when the third round still requires changes, at expiry or at a
stall. Such a loop is not restarted under a new loop ID without the user's
word: tell the user what is still open. On acceptance in any round, go on as
"Review" above allows.

## Data

No crash record tables (TIMS or CCRS downloads, or the tables built from
them), City of Los Altos map files or state school lists are committed here;
records come from the sources. Maps and reports drawn from real records, such
as the crash map and its PDFs, may be published with the TIMS and CCRS
credits. The only map data in the repository is the demo city's, in
`demo/claremont/`, from OpenStreetMap and the Census Bureau with their
licences. Tests use made-up data. See "Crash records" in `docs/guide.md`.

## Tests

- Tests that take most of a minute carry `@slow` (see
  `tests/test_hospital_rates.py`): deselected locally and at push, run in CI.
  Every other test fails after 180 seconds; CI runs about three times
  slower than a laptop, so a test over about 20 s locally may need `@slow`.
- A `Pandas4Warning` is an error: pandas 4 turns these into failures.
- Do not change an expected value to make a failing test pass without saying
  why the new value is right.

## Context window

A full context window is compacted and the session continues. Running low is
not a reason to stop, rush or hand work to a subagent; reach a clean state
first (tree committed or described).
