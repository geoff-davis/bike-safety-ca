"""Merge a pull request once its checks pass, then remove its branch.

    uv run --locked python scripts/merge_when_green.py <PR> --head <SHA>

Run it only once the user has said to merge, and in the background: it waits for CI
(about 12 minutes a run) and prints one line per change of state. It:

- acts only on this repository's pull requests (geoff-davis/bike-safety-ca), named in
  every gh call and by its address for git, whatever the current folder or GH_REPO (#263);
- refuses, before anything else, a pull request from a fork, by anyone but the owner or
  Dependabot, or into any branch but main (#260, #262);
- merges only a change that was reviewed or is exempt from review (#264). Reviewed: the
  pull request's body has a line "Review: plans/<task>_review.md", and that file in the
  --head commit ends with an accepted verdict whose round recorded "Tree: <sha>" (the
  staged tree of the snapshot sent), and the --head commit's files are that tree's,
  the review file aside, or (the merged-main rule) the --head commit is that reviewed
  commit with only merges of main after it, each exactly git's clean merge of its
  parents, and every file the pull request changes against main the reviewed commit's,
  byte for byte; the log says when a pull request passed by that rule. Exempt: every file the pull request changes is on AGENTS.md's
  exempt list (docs/**, *.md but AGENTS.md and CLAUDE.md, uv.lock alone), or Dependabot
  opened it;
- merges (squash) when GitHub reports the pull request clean, the latest CI run for the
  pull request's head (ci.yml, pull_request, this repository) has each required job
  exactly once and each succeeded, no other check ended in anything but success
  (skipped, neutral and stale stop it: #261), and main is in the head (#262), naming
  the head commit it saw, so a commit pushed in the meantime is never merged unchecked;
- with --head (required), the commit that was reviewed and pushed, stops if the pull request's
  head is ever anything else, except, after it asked for an update from main, a merge
  committed by GitHub itself (web-flow) whose parents are an allowed head and a
  commit already on the base branch, and whose tree is exactly their clean merge,
  and says which of those it is not; a gh or git call that fails while checking
  that is tried again at the next look, up to five in a row;
- stops if the pull request's target branch changes from main while it waits, and looks
  at the pull request again just before each merge or update request, sending it only
  if the target, head and author are still the ones checked (MG-10: neither request
  can name the base GitHub must find);
- brings a branch that is behind main up to date, once per head commit, and waits for
  the new run;
- stops on a check that ended in anything but success, a conflict, a closed pull request or the
  timeout, and says which;
- when GitHub refuses a merge or update request (main moved since the look, say),
  prints why and looks again, stopping after five refusals in a row;
- after the merge, checks the pull request reads MERGED, then deletes the remote
  branch only on this approval (the checks above passed for it, even when the script
  starts after the merge) and while it still points at the merged head commit (a
  branch from a fork is left alone), and prints the commands for the local worktree and branch, which
  it never removes;
- checks the deadline before each merge or update, and once a merge is sent, waits
  for MERGED rather than sending another or timing out over it.

Exit status: 0 merged, 1 stopped (checks, conflict, closed, a cleanup that failed),
3 timed out.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

GH = str(Path(__file__).resolve().parent / "gh")
REPO = "geoff-davis/bike-safety-ca"  # every gh call names it; git uses its address (#263)
URL = f"https://github.com/{REPO}.git"
# git over HTTPS with gh's token for the owner (scripts/gh), as SSH can hang here.
GIT = [
    "git",
    "-c",
    "credential.helper=",
    "-c",
    f"credential.helper=!{shlex.quote(GH)} auth git-credential",
]
BASE = "main"
OWNER = "geoff-davis"
DEPENDABOT = {"app/dependabot", "dependabot[bot]", "dependabot"}  # gh's login for the app
AUTHORS = {OWNER, *DEPENDABOT}
WORKFLOW = ".github/workflows/ci.yml"
REQUIRED = ("quality", "test (3.15)")  # main's required checks, by job name (AGENTS.md)
FIELDS = (
    "state,mergeStateStatus,baseRefName,headRefName,headRefOid,isCrossRepository,"
    "statusCheckRollup,author,body"
)
# A check still running: wait. Any other result but success stops the script (#261).
PENDING = {"QUEUED", "IN_PROGRESS", "PENDING", "EXPECTED", "WAITING", "REQUESTED", ""}

Runner = Callable[[list[str]], str]
LOOKS = 5  # failed gh or git calls in a row before checking a head gives up


def gh_env() -> dict[str, str]:
    """The environment for gh: this one without GH_REPO or GH_HOST, which would point it elsewhere."""
    return {k: v for k, v in os.environ.items() if k not in ("GH_REPO", "GH_HOST")}


def git_env() -> dict[str, str]:
    """The environment for git and the gh it runs for credentials (MG-06).

    gh's without GH_REPO and GH_HOST, and without any GIT_ variable (GIT_CONFIG,
    GIT_CONFIG_PARAMETERS, GIT_DIR, GIT_COMMON_DIR and the rest): no system or user
    config, nor config or a repository named in the environment. Every git call, the
    rewrite_rules look included, reads the clone's own config and nothing else, so
    what rewrite_rules finds is what git then uses.
    """
    env = {k: v for k, v in gh_env().items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    return env


def run(args: list[str]) -> str:
    """args' output. Bytes that are not UTF-8 (a file name git lists, MG-09) are kept as
    surrogate escapes, as Python keeps such file names, rather than failing to decode."""
    env = gh_env() if args[:1] == [GH] else git_env() if args[:1] == ["git"] else None
    return subprocess.run(
        args,
        check=True,
        capture_output=True,
        encoding="utf-8",
        errors="surrogateescape",
        env=env,
    ).stdout


def shown(path: str) -> str:
    """A path git listed, printable: a byte that is not UTF-8 reads as U+FFFD (MG-09)."""
    return path.encode("utf-8", "surrogateescape").decode("utf-8", "replace")


def rewrite_rules(sh: Runner) -> str:
    """The clone's rules that would send git elsewhere than URL ("" when none), MG-06."""
    try:
        out = sh(["git", "config", "--includes", "--get-regexp", r"^url\..*insteadof$"])
    except subprocess.CalledProcessError as e:
        if e.returncode == 1:  # none set
            return ""
        raise
    return ", ".join(line.split()[0] for line in out.splitlines() if line.strip())


def failed_checks(view: dict) -> list[str]:
    """The head commit's checks (check runs and status contexts) that ended without success.

    Skipped, neutral and stale count, as any of them can stand in for a run that never
    tested the head (#261); a check still running does not.
    """
    out = []
    for c in view.get("statusCheckRollup") or []:
        if c.get("status", "COMPLETED").upper() != "COMPLETED":
            continue
        result = (c.get("conclusion") or c.get("state") or "").upper()
        if result not in PENDING and result != "SUCCESS":
            out.append(f"{c.get('name') or c.get('context') or '?'} ({result.lower()})")
    return out


def pending_checks(view: dict) -> list[str]:
    """The head commit's checks still running or waiting to start."""
    out = []
    for c in view.get("statusCheckRollup") or []:
        status = (c.get("status") or "COMPLETED").upper()
        result = (c.get("conclusion") or c.get("state") or "").upper()
        if status != "COMPLETED" or result in PENDING:
            out.append(c.get("name") or c.get("context") or "?")
    return out


def refusal(view: dict) -> str:
    """Why the script will not act on this pull request at all, or "" (#260, #262)."""
    if view.get("isCrossRepository"):
        return "its branch is in a fork: only this repository's branches are merged"
    author = (view.get("author") or {}).get("login") or "?"
    if author not in AUTHORS:
        return f"it was opened by {author}: only {OWNER}'s and Dependabot's are merged"
    if view["baseRefName"] != BASE:
        return f"it targets {view['baseRefName']}, not {BASE}"
    return ""


def decide(view: dict, updated_heads: set[str]) -> tuple[str, str]:
    """The next step for a pull request: (action, reason). Actions: done, stop, merge, update, wait."""
    state, merge_state = view["state"], view.get("mergeStateStatus") or "UNKNOWN"
    if state == "MERGED":
        return "done", "merged"
    if state == "CLOSED":
        return "stop", "the pull request is closed"
    failed = failed_checks(view)
    if failed:
        return "stop", "checks did not pass: " + ", ".join(sorted(failed))
    if pending_checks(view):  # whatever GitHub's merge state says (MG-03)
        return "wait", "checks still running: " + ", ".join(sorted(pending_checks(view)))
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
        sh([*GIT, "push", "--quiet", f"--force-with-lease={ref}:{head}", URL, f":{ref}"])
        print(f"deleted the remote branch {branch}")
    except subprocess.CalledProcessError:
        # Refused or failed: look again, since it may be gone or have moved.
        try:
            now_at = sh([*GIT, "ls-remote", URL, ref]).split()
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
                f"repos/{REPO}/commits/{sha}",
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
        status = gh([GH, "api", f"repos/{REPO}/compare/{second}...{base}", "-q", ".status"]).strip()
    except subprocess.CalledProcessError as e:
        raise LookFailed(f"could not compare {second[:7]} with {base}: {_failure(e)}") from e
    if status not in ("ahead", "identical"):  # the base branch must contain the second parent
        return f"its second parent {second[:7]} is not on {base} ({status})"
    try:
        sh([*GIT, "fetch", "--quiet", URL, first, second])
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


REVIEW_LINE = re.compile(r"(?m)^Review:[ \t]*`?(plans/[\w.-]+_review\.md)`?[ \t]*$")
TREE = re.compile(r"(?m)^\W*Tree:\W*([0-9a-f]{40})\b")
# A verdict: the template's "- Verdict: accepted" line, or a "## Verdict ..." heading whose
# first line starts "Accepted" or "Changes required" (the form reviewers write).
VERDICT = re.compile(
    r"(?im)^[-*\s]*verdict:[ \t]*(accepted|changes required)[ \t.]*$"
    r"|^\#\#[ \t]+verdict\b[^\n]*\n\s*(accepted|changes required)\b"
)


def exempt(paths: list[str]) -> bool:
    """Whether every changed path is on AGENTS.md's exempt list (both sides of a rename given)."""
    if paths == ["uv.lock"]:
        return True
    return bool(paths) and all(
        (p.startswith("docs/") or p.endswith(".md"))
        and Path(p).name not in ("AGENTS.md", "CLAUDE.md")
        for p in paths
    )


def accepted_tree(text: str) -> tuple[str, str]:
    """(tree, "") from a review file whose last verdict is an acceptance, or ("", why not)."""
    verdicts = list(VERDICT.finditer(text))
    if not verdicts:
        return "", "it has no verdict"
    last = verdicts[-1]
    if (last.group(1) or last.group(2)).lower() != "accepted":
        return "", "its last verdict is changes required"
    trees = TREE.findall(text, 0, last.start())
    if not trees:
        return "", "no round before its accepted verdict recorded a Tree: line"
    return trees[-1], ""


def not_approved(view: dict, head: str, gh: Runner, sh: Runner) -> str:
    """Why the change may not merge on the standing approval, or "" when it may (#264).

    Reviewed: the body names a review file; in the reviewed head commit that file's last
    verdict is an acceptance, and the head's files are the tree its round recorded,
    the review file aside. Otherwise exempt: Dependabot's, or every path the head
    changes since it left main is exempt (MG-09: the pinned head's own files, not the
    pull request's current ones). Every path is from the repository's top, wherever
    the script runs (MG-01). Raises LookFailed when a gh or git call fails (MG-08).
    """
    named = REVIEW_LINE.findall(view.get("body") or "")
    if len(named) > 1:
        return "the body has more than one Review: line"
    if not named and (view.get("author") or {}).get("login") in DEPENDABOT:
        return ""
    try:
        if named:
            path = named[0]
            sh([*GIT, "fetch", "--quiet", URL, head])
            try:
                text = sh(["git", "show", f"{head}:{path}"])
            except subprocess.CalledProcessError as e:
                err = e.stderr or ""
                if "does not exist" in err or "exists on disk, but not in" in err:
                    return f"{path} is not in {head[:7]}"
                raise
            tree, why = accepted_tree(text)
            if why:
                return f"{path}: {why}"
            scope = ["--", ":(top)", f":(top,exclude){path}"]
            try:
                sh(["git", "diff", "--quiet", tree, head, *scope])
                return ""
            except subprocess.CalledProcessError as e:
                if e.returncode != 1:  # not a difference: a missing tree, or git failed
                    raise
            files = sh(["git", "diff", "--name-only", "-z", tree, head, *scope]).split("\0")
            differs = (
                f"{head[:7]} is not the accepted snapshot (tree {tree[:7]}): it differs in "
                + ", ".join([shown(f) for f in files if f][:5])
            )
            why = only_main_merged(tree, head, scope, sh)
            if why:
                return f"{differs}; {why}"
            print(
                f"{head[:7]} approved by the merged-main rule:"
                " the reviewed commit and clean merges of main, its own files unchanged"
            )
            return ""
        tip = sh([*GIT, "ls-remote", URL, f"refs/heads/{BASE}"]).split()
        if not tip:
            raise LookFailed(f"{BASE} not found at {URL}")
        sh([*GIT, "fetch", "--quiet", URL, head, tip[0]])
        fork = sh(["git", "merge-base", tip[0], head]).strip()
        # --no-renames: a rename is its old path deleted and its new one added, both judged.
        # -z: the names as they are, not quoted and escaped (MG-09: docs/café.md).
        out = sh(["git", "diff", "--name-only", "--no-renames", "-z", fork, head, "--", ":(top)"])
    except subprocess.CalledProcessError as e:
        raise LookFailed(f"could not check the approval of {head[:7]}: {_failure(e)}") from e
    paths = sorted(set(out.split("\0")) - {""})
    if exempt(paths):
        return ""
    outside = [shown(p) for p in paths if not exempt([p])][:5]
    return (
        "the body has no Review: line and not every changed file is exempt from review"
        f" ({', '.join(outside) or 'no files'})"
    )


MERGES = 20  # the most merges of main the merged-main rule follows back to the reviewed commit


def only_main_merged(tree: str, head: str, scope: list[str], sh: Runner) -> str:
    """Why head is not the reviewed commit with only clean merges of main after it, or ""
    when it is (the merged-main rule, Geoff 2026-12-11).

    From head back along first parents to the first commit whose files are the accepted
    tree's (``scope``: the review file aside), every commit is a merge of two parents,
    the second already on main, whose tree is exactly the clean merge git merge-tree
    makes of them: no conflict resolved by hand and no edit. And every file the pull
    request changes against main is the reviewed commit's, byte for byte. CI on the head
    is checked as for any merge. Raises CalledProcessError when git fails.
    """
    tip: list[str] = []

    def main_tip() -> str:
        # Asked for only once a merge needs it (MC-01): a head that is no merge is
        # refused from local objects alone.
        if not tip:
            found = sh([*GIT, "ls-remote", URL, f"refs/heads/{BASE}"]).split()
            if not found:
                raise LookFailed(f"{BASE} not found at {URL}")
            sh([*GIT, "fetch", "--quiet", URL, found[0]])
            tip.append(found[0])
        return tip[0]

    commit = head
    # Up to MERGES merges, then the commit they lead back to is compared too (MC-02).
    for depth in range(MERGES + 1):
        try:
            sh(["git", "diff", "--quiet", tree, commit, *scope])
            break
        except subprocess.CalledProcessError as e:
            if e.returncode != 1:
                raise
        if depth == MERGES:
            return f"no reviewed commit within {MERGES} merges of {head[:7]}"
        parents = sh(["git", "rev-list", "--parents", "-n", "1", commit]).split()[1:]
        if len(parents) != 2:
            return f"{commit[:7]} is not the reviewed files nor a merge of main"
        first, second = parents
        on = main_tip()  # MC-03: a failed lookup is not an answer about ancestry
        try:
            sh(["git", "merge-base", "--is-ancestor", second, on])
        except subprocess.CalledProcessError as e:
            if e.returncode != 1:
                raise
            return f"{commit[:7]} merges {second[:7]}, which is not on {BASE}"
        try:
            clean = sh(["git", "merge-tree", "--write-tree", first, second]).split()
        except subprocess.CalledProcessError as e:
            if e.returncode != 1:
                raise
            return f"{commit[:7]} resolved a conflict of {first[:7]} and {second[:7]} by hand"
        own = sh(["git", "rev-parse", f"{commit}^{{tree}}"]).strip()
        if not clean or clean[0] != own:
            return f"{commit[:7]} is not the clean merge of its parents"
        commit = first
    fork = sh(["git", "merge-base", main_tip(), head]).strip()
    out = sh(["git", "diff", "--name-only", "--no-renames", "-z", fork, head, "--", ":(top)"])
    paths = [p for p in out.split("\0") if p]
    if not paths:
        return ""
    try:
        sh(["git", "diff", "--quiet", commit, head, "--", *[f":(top,literal){p}" for p in paths]])
    except subprocess.CalledProcessError as e:
        if e.returncode != 1:
            raise
        return f"a file the pull request changes differs from the reviewed commit {commit[:7]}"
    return ""


RECHECK = "state,baseRefName,headRefOid,isCrossRepository,author"


def changed_since(view: dict, pr: int, gh: Runner) -> str:
    """How the pull request changed since view in what a merge or update relies on, or "" (MG-10)."""
    now = json.loads(gh([GH, "pr", "view", str(pr), "--repo", REPO, "--json", RECHECK]))
    no = refusal(now)
    if no:
        return no
    if now["state"] != "OPEN":
        return f"it is now {now['state'].lower()}"
    if now["headRefOid"] != view["headRefOid"]:
        return f"its head is now {now['headRefOid'][:7]}"
    return ""


def ci_not_passed(head: str, gh: Runner) -> tuple[str, str]:
    """("", "") when the latest ci.yml pull_request run of this repository on head passed.

    Passed: the run completed with success, and each required job is in it exactly
    once, a success, with every page of jobs read (#261, MG-04). Otherwise ("wait",
    why) while there is no run yet, it is still going or a lookup failed, or ("stop", why).
    """

    def pages(path: str) -> list[dict]:
        return json.loads(gh([GH, "api", "--paginate", "--slurp", path]))

    try:
        runs = [
            r
            for page in pages(
                f"repos/{REPO}/actions/runs?head_sha={head}&event=pull_request&per_page=100"
            )
            for r in page["workflow_runs"]
            if r.get("path") == WORKFLOW
            and r.get("head_sha") == head
            and r.get("event") == "pull_request"
            and (r.get("head_repository") or {}).get("full_name") == REPO
        ]
        if not runs:
            return "wait", f"no CI run on {head[:7]} yet"
        latest = max(runs, key=lambda r: (r.get("run_number", 0), r.get("run_attempt", 0), r["id"]))
        if (latest.get("status") or "").lower() != "completed":
            return "wait", f"CI run {latest['id']} is {latest.get('status')}"
        if (latest.get("conclusion") or "").lower() != "success":
            return "stop", f"CI run {latest['id']} ended in {latest.get('conclusion')}"
        got = pages(f"repos/{REPO}/actions/runs/{latest['id']}/jobs?per_page=100")
    except subprocess.CalledProcessError as e:
        return "wait", f"could not read the CI run: {_failure(e)}"
    jobs = [j for page in got for j in page["jobs"]]
    if not got or len(jobs) != got[0].get("total_count"):
        return "wait", f"read {len(jobs)} of CI run {latest['id']}'s jobs, not all"
    for name in REQUIRED:
        found = [j for j in jobs if j.get("name") == name]
        if len(found) != 1:
            return "stop", f"CI run {latest['id']} has {len(found)} jobs named {name!r}, not one"
        job = found[0]
        if (job.get("status") or "").lower() != "completed":
            return "wait", f"{name} is still running"
        if (job.get("conclusion") or "").lower() != "success":
            return "stop", f"{name} ended in {job.get('conclusion')}"
    return "", ""


def main(
    argv: list[str],
    gh: Runner = run,
    sh: Runner = run,
    sleep: Callable[[float], None] = time.sleep,
    now: Callable[[], float] = time.monotonic,
) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("pr", type=int)
    p.add_argument(
        "--head", required=True, help="the reviewed commit: stop if the head becomes another"
    )
    p.add_argument("--timeout-min", type=float, default=60)
    p.add_argument("--interval", type=float, default=30, help="seconds between looks")
    a = p.parse_args(argv)
    deadline, updated, last, merge_sent = now() + 60 * a.timeout_min, set(), None, ""
    grace = 0
    allowed, update_pending = {a.head}, False
    failures = 0  # failed checks in a row of whether the head is GitHub's update
    refused = 0  # merge or update requests GitHub refused (or that failed) in a row
    approved, approval_tries = False, 0  # reviewed or exempt (#264), checked once
    base = BASE
    try:
        rules = rewrite_rules(sh)
    except subprocess.CalledProcessError as e:
        print(f"could not read this clone's git config: {_failure(e)}")
        return 1
    if rules:
        print(
            f"this clone's git config rewrites addresses ({rules}): git could reach another repository"
        )
        return 1
    while True:
        view = json.loads(gh([GH, "pr", "view", str(a.pr), "--repo", REPO, "--json", FIELDS]))
        action, reason = decide(view, updated)
        no = refusal(view) if action != "done" else ""
        if no:  # before any other check (#260, #262)
            action, reason = "stop", f"not merged on the standing approval: {no}"
        elif action != "stop" and not approved:
            # Also when already merged: the branch is deleted only on this approval (MG-02).
            try:
                why = not_approved(view, a.head, gh, sh)
                approved = not why
            except LookFailed as e:
                approval_tries += 1
                why = f"{e} ({approval_tries} of {LOOKS} tries)"
                if approval_tries < LOOKS:
                    action, reason, why = "wait", f"could not check the review: {why}", ""
            if why and action == "done":
                action, reason = (
                    "stop",
                    f"merged, but not on this approval ({why}): the branch is left alone",
                )
            elif why:
                action, reason = "stop", f"not merged on the standing approval: {why}"
        if approved and action not in ("done", "stop") and view["headRefOid"] not in allowed:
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
            # The branch goes only for a pull request this approval covers, merged at the
            # pinned head or GitHub's update of it (MG-02).
            no = refusal(view) or ("" if approved else "its approval was not checked")
            if no or view["headRefOid"] not in allowed:
                why = (
                    no
                    or f"its head {view['headRefOid'][:7]} is not {a.head[:7]} or an update of it checked here"
                )
                print(f"merged, but not on this approval ({why}): the branch is left alone")
                return 1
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
        if action == "merge":
            # The required jobs themselves, not only GitHub's word that the pull request is clean (#261).
            step, why = ci_not_passed(view["headRefOid"], gh)
            if step:
                line = f"#{a.pr} {view['headRefOid'][:7]} {step}: {why}"
                if line != last:
                    print(f"{datetime.now():%H:%M:%S} {line}", flush=True)
                    last = line
                if step == "stop":
                    return 1
                sleep(a.interval)
                continue
        try:
            if action == "merge":
                head = view["headRefOid"]
                # main in the head (#262): one GitHub reports clean can still be behind it.
                status = gh(
                    [GH, "api", f"repos/{REPO}/compare/{BASE}...{head}", "-q", ".status"]
                ).strip()
                if status not in ("ahead", "identical"):
                    if head in updated:
                        sleep(a.interval)
                        continue
                    action = "update"
                    print(
                        f"{datetime.now():%H:%M:%S} #{a.pr} {head[:7]} update: {BASE} is not in the head ({status})",
                        flush=True,
                    )
            # The pull request again, after those lookups (MG-10): neither request can name
            # the base GitHub must find, so look just before sending.
            changed = changed_since(view, a.pr, gh)
            if changed:
                print(
                    f"{datetime.now():%H:%M:%S} #{a.pr} {action} not sent: {changed}; looking again",
                    flush=True,
                )
                last = None
                sleep(a.interval)
                continue
            # The lookups above, that read included, take time too: the deadline is read
            # last, just before either request (MG-07).
            if now() > deadline:
                print(f"timed out after {a.timeout_min:g} minutes, last: {reason}")
                return 3
            if action == "merge":
                gh(
                    [
                        GH,
                        "pr",
                        "merge",
                        str(a.pr),
                        "--repo",
                        REPO,
                        "--squash",
                        "--match-head-commit",
                        head,
                    ]
                )
                merge_sent, refused = head, 0
            elif action == "update":
                # Pending even if the request fails: it may have reached GitHub regardless.
                update_pending = True
                # Only the head checked above is updated: GitHub refuses if it moved (MG-05).
                gh(
                    [
                        GH,
                        "api",
                        "--method",
                        "PUT",
                        f"repos/{REPO}/pulls/{a.pr}/update-branch",
                        "-f",
                        f"expected_head_sha={view['headRefOid']}",
                    ]
                )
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
