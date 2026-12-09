"""Merge a pull request once its checks pass, then remove its branch.

    uv run --locked python scripts/merge_when_green.py <PR> --head <SHA>

Run it only once the user has said to merge, and in the background: it waits for CI
(about 12 minutes a run) and prints one line per change of state. It:

- merges (squash) when GitHub reports the pull request clean, naming the head commit
  it saw, so a commit pushed in the meantime is never merged unchecked;
- with --head, the commit that was reviewed and pushed, stops if the pull request's
  head is ever anything else, except, after it asked for an update from main, a merge
  committed by GitHub itself (web-flow) whose parents are an allowed head and a
  commit already on the base branch, and whose tree is exactly their clean merge,
  and says which of those it is not; a gh or git call that fails while checking
  that is tried again at the next look, up to five in a row;
- stops if the pull request's target branch changes while it waits;
- brings a branch that is behind main up to date, once per head commit, and waits for
  the new run;
- stops on a failed or cancelled check, a conflict, a closed pull request or the
  timeout, and says which;
- when GitHub refuses a merge or update request (main moved since the look, say),
  prints why and looks again, stopping after five refusals in a row;
- after the merge, checks the pull request reads MERGED, then deletes the remote
  branch only while it still points at the merged head commit (a branch from a fork
  is left alone), and prints the commands for the local worktree and branch, which
  it never removes;
- checks the deadline before each merge or update, and once a merge is sent, waits
  for MERGED rather than sending another or timing out over it.

Exit status: 0 merged, 1 stopped (checks, conflict, closed, a cleanup that failed),
3 timed out.
"""

from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import sys
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

GH = str(Path(__file__).resolve().parent / "gh")
FIELDS = (
    "state,mergeStateStatus,baseRefName,headRefName,headRefOid,isCrossRepository,statusCheckRollup"
)
FAILED = {"FAILURE", "CANCELLED", "TIMED_OUT", "ACTION_REQUIRED", "STARTUP_FAILURE", "ERROR"}

Runner = Callable[[list[str]], str]
LOOKS = 5  # failed gh or git calls in a row before checking a head gives up


def run(args: list[str]) -> str:
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout


def failed_checks(view: dict) -> list[str]:
    """Names of the head commit's checks that failed (check runs and status contexts)."""
    out = []
    for c in view.get("statusCheckRollup") or []:
        result = c.get("conclusion") or c.get("state") or ""
        if result.upper() in FAILED:
            out.append(c.get("name") or c.get("context") or "?")
    return out


def decide(view: dict, updated_heads: set[str]) -> tuple[str, str]:
    """The next step for a pull request: (action, reason). Actions: done, stop, merge, update, wait."""
    state, merge_state = view["state"], view.get("mergeStateStatus") or "UNKNOWN"
    if state == "MERGED":
        return "done", "merged"
    if state == "CLOSED":
        return "stop", "the pull request is closed"
    failed = failed_checks(view)
    if failed:
        return "stop", "checks failed: " + ", ".join(sorted(failed))
    if merge_state == "DIRTY":
        return "stop", "conflicts with main: merge main into the branch and resolve them"
    if merge_state == "CLEAN":
        return "merge", "checks passed"
    if merge_state == "BEHIND":
        if view["headRefOid"] in updated_heads:
            return "wait", "behind main, update already sent"
        return "update", "behind main"
    if merge_state == "UNSTABLE":
        return "stop", "a check that is not required is failing; look before merging"
    return "wait", merge_state.lower()  # BLOCKED (checks running), UNKNOWN, HAS_HOOKS


def remove_branch(view: dict, sh: Runner) -> bool:
    """Delete the merged remote branch if it still points at the merged head; False if that failed.

    The deletion carries the merged head as the expected old value, so git refuses it
    if the branch moved after it was looked at, however short the gap. The local
    worktree and branch are left alone: git worktree remove deletes ignored files and
    can drop a detached commit, and has no expected-commit check.
    """
    branch, head = view["headRefName"], view["headRefOid"]
    if view.get("isCrossRepository"):
        print(f"{branch} is a fork's branch: left alone")
        return True
    ref = f"refs/heads/{branch}"
    try:
        sh(["git", "push", "--quiet", f"--force-with-lease={ref}:{head}", "origin", f":{ref}"])
        print(f"deleted the remote branch {branch}")
    except subprocess.CalledProcessError:
        # Refused or failed: look again, since it may be gone or have moved.
        try:
            now_at = sh(["git", "ls-remote", "origin", ref]).split()
        except subprocess.CalledProcessError as e:
            print(f"could not delete or look up the remote branch {branch}: {e.stderr or e}")
            return False
        if not now_at:
            print(f"remote branch {branch} already gone")
        elif now_at[0] != head:
            print(
                f"remote branch {branch} has moved past the merged head ({now_at[0][:7]}): left alone"
            )
        else:
            print(f"could not delete the remote branch {branch}")
            return False
    # Quoted for pasting into a shell: git allows ; $ ` ' & and more in branch names.
    ref = shlex.quote(f"refs/heads/{branch}")
    print(
        f"the local side is yours to tidy: git worktree remove <its path> (it also deletes"
        f" ignored files), then git update-ref -d {ref} {head}, which deletes"
        " the branch only while it is still at the merged commit"
    )
    return True


class LookFailed(Exception):
    """A gh or git call failed while checking a head, so it may succeed if tried again."""


def _failure(e: subprocess.CalledProcessError) -> str:
    """The telling line of what a failed call printed on stderr, or the error itself.

    That is the first line git or ssh marks as the error ("ssh: ...", "fatal: ...",
    "error: ..."), as git ends a failed fetch with advice ("... and the repository
    exists."); otherwise the last line.
    """
    lines = [line.strip() for line in (e.stderr or "").splitlines() if line.strip()]
    marked = [x for x in lines if x.lower().startswith(("ssh:", "fatal:", "error:"))]
    return (marked or lines or [str(e)])[0 if marked else -1]


def not_the_update(sha: str, allowed: set[str], base: str, gh: Runner, sh: Runner) -> str:
    """Why sha is not exactly GitHub's clean merge of the base branch into an allowed head.

    "" when it is. That is what update-branch makes: committed by GitHub itself
    (web-flow), two parents, the first an allowed head and the second already on the
    base branch, and a tree identical to the clean merge of the two, which git
    merge-tree computes without touching any checkout. A merge carrying any other
    change, such as an edit made while resolving a conflict in the browser, has
    another tree. Raises LookFailed when a gh or git call fails, as a network error
    says nothing about the commit.
    """
    try:
        out = gh(
            [
                GH,
                "api",
                f"repos/{{owner}}/{{repo}}/commits/{sha}",
                "-q",
                '"\\(.committer.login // "-") \\(.commit.tree.sha) \\([.parents[].sha] | join(" "))"',
            ]
        ).split()
    except subprocess.CalledProcessError as e:
        raise LookFailed(f"could not read commit {sha[:7]}: {_failure(e)}") from e
    if len(out) < 2:
        return f"GitHub returned no commit {sha[:7]}"
    if out[0] != "web-flow":
        return f"it was committed by {out[0]}, not by GitHub (web-flow)"
    if len(out) != 4:
        return f"it has {len(out) - 2} parents, not two"
    tree, first, second = out[1], out[2], out[3]
    if first not in allowed:
        return f"its first parent {first[:7]} is not the reviewed commit"
    try:
        status = gh(
            [GH, "api", f"repos/{{owner}}/{{repo}}/compare/{second}...{base}", "-q", ".status"]
        ).strip()
    except subprocess.CalledProcessError as e:
        raise LookFailed(f"could not compare {second[:7]} with {base}: {_failure(e)}") from e
    if status not in ("ahead", "identical"):  # the base branch must contain the second parent
        return f"its second parent {second[:7]} is not on {base} ({status})"
    try:
        sh(["git", "fetch", "--quiet", "origin", first, second])
    except subprocess.CalledProcessError as e:
        raise LookFailed(f"could not fetch {first[:7]} and {second[:7]}: {_failure(e)}") from e
    try:
        clean = sh(["git", "merge-tree", "--write-tree", first, second]).split()
    except subprocess.CalledProcessError as e:
        if e.returncode == 1:  # git merge-tree's answer for a conflict
            return f"{first[:7]} and {second[:7]} conflict, so its tree was resolved by hand"
        raise LookFailed(f"could not merge {first[:7]} and {second[:7]}: {_failure(e)}") from e
    if not clean or clean[0] != tree:
        return "its tree is not the clean merge of its parents"
    return ""


def main(
    argv: list[str],
    gh: Runner = run,
    sh: Runner = run,
    sleep: Callable[[float], None] = time.sleep,
    now: Callable[[], float] = time.monotonic,
) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("pr", type=int)
    p.add_argument("--head", help="the reviewed commit: stop if the head becomes another")
    p.add_argument("--timeout-min", type=float, default=60)
    p.add_argument("--interval", type=float, default=30, help="seconds between looks")
    a = p.parse_args(argv)
    deadline, updated, last, merge_sent = now() + 60 * a.timeout_min, set(), None, ""
    grace = 0
    allowed, update_pending = {a.head} if a.head else set(), False
    failures = 0  # failed checks in a row of whether the head is GitHub's update
    refused = 0  # merge or update requests GitHub refused (or that failed) in a row
    base = ""  # the target branch first seen: a retargeted pull request stops the script
    while True:
        view = json.loads(gh([GH, "pr", "view", str(a.pr), "--json", FIELDS]))
        action, reason = decide(view, updated)
        base = base or view["baseRefName"]
        if action != "done" and view["baseRefName"] != base:
            action, reason = (
                "stop",
                f"the pull request now targets {view['baseRefName']}, not {base}",
            )
        elif allowed and action not in ("done", "stop") and view["headRefOid"] not in allowed:
            # A stop from decide (a failed check, a conflict, closed) stands as it is.
            sha, why = view["headRefOid"], "no update from main was asked for"
            if update_pending:
                try:
                    why = not_the_update(sha, allowed, base, gh, sh)
                    failures = 0
                except LookFailed as e:
                    failures += 1
                    why = f"{e} ({failures} of {LOOKS} tries)"
            if update_pending and not why:
                allowed.add(sha)  # our own update from main
                update_pending, refused = False, 0  # so a request went through after all
            elif update_pending and failures and failures < LOOKS:
                action, reason = "wait", f"could not check it is GitHub's update: {why}"
            else:
                action, reason = (
                    "stop",
                    f"head is not the reviewed commit {a.head[:7]} or GitHub's update of it: {why}",
                )
        line = f"#{a.pr} {view['headRefOid'][:7]} {action}: {reason}"
        if line != last:
            print(f"{datetime.now():%H:%M:%S} {line}", flush=True)
            last = line
        if action == "done":
            return 0 if remove_branch(view, sh) else 1
        if action == "stop":
            return 1
        if merge_sent:
            # A merge was sent: wait for GitHub to report it, without sending another.
            grace += 1
            if merge_sent != view["headRefOid"] or grace > 20:
                print(f"merge sent for {merge_sent[:7]} but not reported: look at the pull request")
                return 1
            sleep(5)
            continue
        if now() > deadline:
            print(f"timed out after {a.timeout_min:g} minutes, last: {reason}")
            return 3
        try:
            if action == "merge":
                head = view["headRefOid"]
                gh([GH, "pr", "merge", str(a.pr), "--squash", "--match-head-commit", head])
                merge_sent, refused = head, 0
            elif action == "update":
                # Pending even if the request fails: it may have reached GitHub regardless.
                update_pending = True
                gh([GH, "pr", "update-branch", str(a.pr)])
                updated.add(view["headRefOid"])
                refused = 0
        except subprocess.CalledProcessError as e:
            # Most often main moved since the look: look again rather than stop.
            refused += 1
            print(
                f"{datetime.now():%H:%M:%S} #{a.pr} {action} refused ({refused} of {LOOKS}):"
                f" {_failure(e)}",
                flush=True,
            )
            if refused >= LOOKS:
                return 1
            last = None  # print the next look even if it reads as before
        sleep(a.interval if action == "wait" else 5)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
