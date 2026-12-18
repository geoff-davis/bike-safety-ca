"""scripts/merge_when_green.py, with gh and git replaced by scripted answers."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import shlex
import subprocess
from collections.abc import Sequence
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "merge_when_green.py"
_spec = importlib.util.spec_from_file_location("merge_when_green", SCRIPT)
assert _spec is not None and _spec.loader is not None
mwg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mwg)

OK = {"name": "quality", "status": "COMPLETED", "conclusion": "SUCCESS"}
UPDATE = {"ccccccc3": "web-flow tttt aaaaaaa1 0000000"}  # GitHub's merge of main into the head


def view(
    merge_state: str, head: str = "aaaaaaa1", state: str = "OPEN", checks: list | None = None
) -> dict:
    return {
        "state": state,
        "baseRefName": "main",
        "mergeStateStatus": merge_state,
        "headRefName": "task",
        "headRefOid": head,
        "statusCheckRollup": [OK] if checks is None else checks,
        "isCrossRepository": False,
        "author": {"login": "geoff-davis"},
        "body": "",
    }


def ci_run(
    head: str, jobs: Sequence[tuple[str, str, str | None]] | None = None, **kw: object
) -> dict:
    """A CI workflow run on head; jobs are (name, status, conclusion), both required ones passed by default."""
    run = {
        "id": 100,
        "run_number": 1,
        "run_attempt": 1,
        "path": ".github/workflows/ci.yml",
        "head_sha": head,
        "event": "pull_request",
        "status": "completed",
        "conclusion": "success",
        "head_repository": {"full_name": "geoff-davis/bike-safety-ca"},
        "_jobs": jobs
        if jobs is not None
        else [("quality", "completed", "success"), ("test (3.15)", "completed", "success")],
    }
    run.update(kw)
    return run


@pytest.mark.parametrize(
    ("v", "action"),
    [
        (view("CLEAN", state="MERGED"), "done"),
        (view("CLEAN", state="CLOSED"), "stop"),
        (view("CLEAN"), "merge"),
        (view("BEHIND"), "update"),
        (
            view(
                "BLOCKED",
                checks=[{"name": "test (3.12)", "status": "IN_PROGRESS", "conclusion": None}],
            ),
            "wait",
        ),
        (view("UNKNOWN"), "wait"),
        (view("DIRTY"), "stop"),
        (view("UNSTABLE"), "stop"),
        (view("BLOCKED", checks=[{"name": "test (3.12)", "conclusion": "FAILURE"}]), "stop"),
        (view("BLOCKED", checks=[{"context": "legacy", "state": "ERROR"}]), "stop"),
        (view("BLOCKED", checks=[{"name": "test (3.14)", "conclusion": "CANCELLED"}]), "stop"),
    ],
)
def test_decide(v: dict, action: str) -> None:
    assert mwg.decide(v, set())[0] == action


def test_a_branch_is_updated_once_per_head() -> None:
    assert mwg.decide(view("BEHIND"), {"aaaaaaa1"})[0] == "wait"
    assert mwg.decide(view("BEHIND", head="bbbbbbb2"), {"aaaaaaa1"})[0] == "update"


def test_failed_checks_are_named() -> None:
    checks = [
        OK,
        {"name": "test (3.12)", "conclusion": "FAILURE"},
        {"context": "ci/x", "state": "ERROR"},
    ]
    assert (
        mwg.decide(view("BLOCKED", checks=checks), set())[1]
        == "checks did not pass: ci/x (error), test (3.12) (failure)"
    )


class Fake:
    """gh and git: answers pr view from a script of views and records every other call.

    remote and local are where the branch is when the deletion runs ("HEAD" for the
    merged head, None for gone), so a value other than "HEAD" is a branch that moved
    or vanished after the merge.
    """

    def __init__(
        self,
        views: list[dict],
        remote: str | None = "HEAD",
        local: str = "HEAD",
        push_fails: bool = False,
        lookup_fails: bool = False,
        commits: dict[str, str] | None = None,
        lock_held: bool = False,
    ) -> None:
        self.views, self.remote, self.local = views, remote, local
        self.push_fails, self.lookup_fails = push_fails, lookup_fails
        self.commits, self.lock_held = commits or {}, lock_held
        self.compare: dict[str, str] = {}
        self.merge_conflict = False
        self.files = ["docs/guide.md"]  # the pull request's changed files: exempt by default
        self.runs: dict[str, list[dict]] | None = None  # CI runs by head; None: one that passed
        self.blobs: dict[str, str] = {}  # git show <commit>:<path> answers
        self.differs: list[str] = []  # files where the head differs from the accepted tree
        self.rewrites = ""  # the clone's url.*.insteadof rules, as git config prints them
        self.total: int | None = None  # the jobs' total_count, when not their number
        self.seen: dict = views[0] if views else {}  # the view last answered
        self.recheck: dict | None = None  # the look just before a write, when not the view
        # Calls that fail with a network error, and how many times each does before working.
        self.fails: dict[str, int] = {}
        self.calls: list[list[str]] = []

    def broken(self, name: str, args: list[str]) -> None:
        if self.fails.get(name, 0) > 0:
            self.fails[name] -= 1
            raise subprocess.CalledProcessError(128, args, "", "warning: x\nfatal: network down")

    def at(self, where: str | None) -> str | None:
        return str(self.views[-1]["headRefOid"]) if where == "HEAD" else where

    def gh(self, args: list[str]) -> str:
        call = args[1:]
        self.calls.append(call)
        if call[:2] == ["pr", "view"] and call[-1] == mwg.RECHECK:
            # The look just before a merge or update: the view now, not the next one.
            return json.dumps(self.recheck or self.seen)
        if call[:2] == ["pr", "view"]:
            self.seen = self.views.pop(0) if len(self.views) > 1 else self.views[0]
            return json.dumps(self.seen)
        if call[:2] == ["pr", "merge"]:
            self.broken("merge", args)
        if call[:2] == ["pr", "update-branch"]:
            self.broken("update", args)
        path = next((a for a in call if a.startswith("repos/")), "")
        if call[0] == "api" and path.endswith("/update-branch"):
            self.broken("update", args)
            return "{}"
        if call[0] == "api" and "/actions/runs/" in path:
            self.broken("jobs", args)
            run_id = int(path.split("/actions/runs/")[1].split("/")[0])
            jobs = next(r["_jobs"] for rs in self._runs().values() for r in rs if r["id"] == run_id)
            listed = [{"name": n, "status": st, "conclusion": c} for n, st, c in jobs]
            total = len(listed) if self.total is None else self.total
            return json.dumps([{"total_count": total, "jobs": listed}])
        if call[0] == "api" and "/actions/runs?" in path:
            self.broken("runs", args)
            head = path.split("head_sha=")[1].split("&")[0]
            return json.dumps([{"workflow_runs": self._runs().get(head, [ci_run(head)])}])
        if call[0] == "api" and "/compare/" in call[1]:
            self.broken("compare", args)
            second = call[1].rsplit("/", 1)[1].split("...")[0]
            return self.compare.get(second, "ahead") + "\n"
        if call[0] == "api" and "/commits/" in call[1]:
            self.broken("commit", args)
            return self.commits.get(call[1].rsplit("/", 1)[1], "someone tttt 1111111") + "\n"
        return ""

    def _runs(self) -> dict[str, list[dict]]:
        if self.runs is None:
            return {str(v["headRefOid"]): [ci_run(str(v["headRefOid"]))] for v in self.views}
        return self.runs

    def sh(self, args: list[str]) -> str:
        if args[: len(mwg.GIT)] == mwg.GIT:  # git by the repository's address, with gh's token
            args = ["git", *args[len(mwg.GIT) :]]
        self.calls.append(args)
        if args[:2] == ["git", "config"]:
            if not self.rewrites:
                raise subprocess.CalledProcessError(1, args, "", "")
            return self.rewrites
        if args[:2] == ["git", "ls-remote"] and args[-1] == "refs/heads/main":
            self.broken("ls-main", args)
            return "1234567\trefs/heads/main\n"
        if args[:2] == ["git", "merge-base"]:
            self.broken("merge-base", args)
            return "fork000\n"
        if args[:4] == ["git", "diff", "--name-only", "--no-renames"]:
            return "".join(f + "\0" for f in self.files)
        if args[:2] == ["git", "show"]:
            self.broken("show", args)
            if args[2] not in self.blobs:
                raise subprocess.CalledProcessError(128, args, "", "fatal: path does not exist")
            return self.blobs[args[2]]
        if args[:3] == ["git", "diff", "--quiet"]:
            self.broken("diff", args)
            if self.differs:
                raise subprocess.CalledProcessError(1, args, "", "")
        if args[:3] == ["git", "diff", "--name-only"]:
            return "".join(f + "\0" for f in self.differs)
        head = str(self.views[-1]["headRefOid"])
        if args[:2] == ["git", "push"]:
            if self.push_fails or self.at(self.remote) != head:  # the lease, or no access
                raise subprocess.CalledProcessError(1, args, "", "rejected")
            self.remote = None
        if args[:2] == ["git", "ls-remote"]:
            if self.lookup_fails:
                raise subprocess.CalledProcessError(128, args, "", "network")
            sha = self.at(self.remote)
            return f"{sha}\trefs/heads/task\n" if sha else ""
        if args[:3] == ["git", "worktree", "list"]:
            tip = self.at(self.local)
            return f"worktree /w/main\nHEAD 1\nbranch refs/heads/main\n\nworktree /w/task\nHEAD {tip}\nbranch refs/heads/task\n"
        if args[:2] == ["git", "fetch"]:
            # The approval's fetch of main's tip, or the fetch of an update's parents.
            self.broken("fetch-main" if "1234567" in args else "fetch", args)
        if args[:2] == ["git", "merge-tree"]:
            self.broken("merge-tree", args)
            if self.merge_conflict:
                raise subprocess.CalledProcessError(1, args, "", "conflict")
            return "tttt\n"  # the clean merge's tree
        if args[:2] == ["git", "-C"] and args[3:] == ["rev-parse", "HEAD"]:
            return f"{self.at(self.local)}\n"
        if args[:3] == ["git", "update-ref", "-d"]:
            if self.lock_held or self.at(self.local) != args[4]:
                raise subprocess.CalledProcessError(1, args, "", "cannot lock ref")
            self.local = None  # type: ignore[assignment]
        if args[:2] == ["git", "rev-parse"]:
            if self.at(self.local) is None:
                raise subprocess.CalledProcessError(1, args, "", "")
            return f"{self.at(self.local)}\n"
        return ""


def go(fake: Fake, *extra: str) -> int:
    clock = iter(range(0, 10**6, 30))
    pinned = () if "--head" in extra else ("--head", "aaaaaaa1")
    return mwg.main(
        ["7", *pinned, *extra],
        gh=fake.gh,
        sh=fake.sh,
        sleep=lambda s: None,
        now=lambda: next(clock),
    )


def is_update(c: list[str]) -> bool:
    return c[0] == "api" and any(a.endswith("/update-branch") for a in c)


def acts(fake: Fake) -> list[list[str]]:
    """What changed something: merge and update requests, and pushes (branch deletions)."""
    return [
        c
        for c in fake.calls
        if c[:2] == ["pr", "merge"] or is_update(c) or c[:2] == ["git", "push"]
    ]


def update_call(head: str = "aaaaaaa1") -> list[str]:
    return [
        "api",
        "--method",
        "PUT",
        f"repos/{mwg.REPO}/pulls/7/update-branch",
        "-f",
        f"expected_head_sha={head}",
    ]


def deletions(fake: Fake) -> list[list[str]]:
    return [
        c
        for c in fake.calls
        if c[:2] == ["git", "push"]
        or c[:3] in (["git", "worktree", "remove"], ["git", "update-ref", "-d"])
    ]


def test_waits_updates_merges_the_head_it_saw_then_cleans_up(
    capsys: pytest.CaptureFixture[str],
) -> None:
    fake = Fake(
        [
            view("BLOCKED"),
            view("BEHIND"),
            view("BLOCKED", head="ccccccc3"),
            view("CLEAN", head="ccccccc3"),
            view("CLEAN", head="ccccccc3", state="MERGED"),
        ],
        commits=UPDATE,  # --head is required now, so the new head must be GitHub's update
    )
    assert go(fake) == 0
    assert acts(fake) == [
        update_call(),
        ["pr", "merge", "7", "--repo", mwg.REPO, "--squash", "--match-head-commit", "ccccccc3"],
        [
            "git",
            "push",
            "--quiet",
            "--force-with-lease=refs/heads/task:ccccccc3",
            mwg.URL,
            ":refs/heads/task",
        ],
    ]
    out = capsys.readouterr().out
    assert "#7 ccccccc merge: checks passed" in out
    assert "git worktree remove" in out  # printed for the owner, never run


def test_the_local_side_is_never_touched() -> None:  # GH-002
    fake = Fake([view("CLEAN", state="MERGED")])
    assert go(fake) == 0
    assert not any(
        c[:2] == ["git", "worktree"] or c[:2] == ["git", "update-ref"] for c in fake.calls
    )
    with pytest.raises(SystemExit):
        go(fake, "--remove-worktree")  # the option is gone


def test_a_forks_branch_is_left_alone(capsys: pytest.CaptureFixture[str]) -> None:  # GH-001
    # A fork's pull request is not this approval's (MG-02): exit 1 now, the branch still untouched.
    fake = Fake([dict(view("CLEAN", state="MERGED"), isCrossRepository=True)])
    assert go(fake) == 1
    assert acts(fake) == []
    assert "merged, but not on this approval (its branch is in a fork" in capsys.readouterr().out


def test_a_remote_branch_that_moved_is_left_alone(
    capsys: pytest.CaptureFixture[str],
) -> None:  # GH-002
    # The deletion carries the merged head, so a branch that moved after any lookup is refused.
    fake = Fake([view("CLEAN", state="MERGED")], remote="bbbbbbb9")
    assert go(fake) == 0
    assert fake.remote == "bbbbbbb9"
    assert "left alone" in capsys.readouterr().out


def test_a_branch_deleted_by_someone_else_is_fine(
    capsys: pytest.CaptureFixture[str],
) -> None:  # GH-003
    fake = Fake([view("CLEAN", state="MERGED")], remote=None)
    assert go(fake) == 0
    assert "already gone" in capsys.readouterr().out


@pytest.mark.parametrize("kw", [{"push_fails": True}, {"push_fails": True, "lookup_fails": True}])
def test_a_failed_remote_deletion_is_a_failure(kw: dict) -> None:  # GH-003
    fake = Fake([view("CLEAN", state="MERGED")], **kw)
    assert go(fake) == 1


def test_a_github_merge_of_a_commit_not_on_main_is_not_taken_for_the_update(
    capsys: pytest.CaptureFixture[str],
) -> None:  # GH-005
    fake = Fake(
        [view("BEHIND"), view("CLEAN", head="ccccccc3")],
        commits={"ccccccc3": "web-flow tttt aaaaaaa1 9999999"},
    )
    fake.compare["9999999"] = "diverged"
    assert go(fake, "--head", "aaaaaaa1") == 1
    assert not any(c[:2] == ["pr", "merge"] for c in fake.calls)
    assert "second parent 9999999 is not on main (diverged)" in capsys.readouterr().out


def test_stops_on_a_failed_check_without_merging() -> None:
    fake = Fake(
        [
            view("BLOCKED"),
            view("BLOCKED", checks=[{"name": "test (3.12)", "conclusion": "FAILURE"}]),
        ]
    )
    assert go(fake) == 1
    assert acts(fake) == []


def test_times_out_while_checks_never_finish(capsys: pytest.CaptureFixture[str]) -> None:
    fake = Fake([view("BLOCKED")])
    assert go(fake, "--timeout-min", "1") == 3
    assert "timed out after 1 minutes" in capsys.readouterr().out


def test_no_merge_after_the_deadline() -> None:  # GH-004
    fake = Fake([view("BLOCKED"), view("BLOCKED"), view("BLOCKED"), view("CLEAN")])
    assert go(fake, "--timeout-min", "1") == 3
    assert acts(fake) == []


def test_a_sent_merge_is_waited_for_not_timed_out_or_resent() -> None:  # GH-004
    fake = Fake([view("CLEAN"), view("CLEAN"), view("CLEAN"), view("CLEAN", state="MERGED")])
    # One minute, not half: the deadline is read again just before the merge (MG-07), and
    # each reading moves this fake clock 30 s; the waits after the merge outlast it all the same.
    assert go(fake, "--timeout-min", "1") == 0
    assert [c for c in acts(fake) if c[:2] == ["pr", "merge"]] == [
        ["pr", "merge", "7", "--repo", mwg.REPO, "--squash", "--match-head-commit", "aaaaaaa1"]
    ]


def test_a_pinned_head_allows_its_own_update_but_stops_on_a_push() -> None:  # RP-003
    fake = Fake(
        [view("BEHIND"), view("BLOCKED", head="ccccccc3"), view("CLEAN", head="ddddddd4")],
        commits=UPDATE,
    )
    assert go(fake, "--head", "aaaaaaa1") == 1
    assert not any(c[:2] == ["pr", "merge"] for c in fake.calls)


def test_a_pinned_head_merges_after_its_own_update() -> None:
    fake = Fake(
        [
            view("BEHIND"),
            view("CLEAN", head="ccccccc3"),
            view("CLEAN", head="ccccccc3", state="MERGED"),
        ],
        commits=UPDATE,
    )
    assert go(fake, "--head", "aaaaaaa1") == 0
    assert [
        "pr",
        "merge",
        "7",
        "--repo",
        mwg.REPO,
        "--squash",
        "--match-head-commit",
        "ccccccc3",
    ] in fake.calls


@pytest.mark.parametrize(
    ("commit", "why"),
    [
        # a merge pushed by a person
        ("geoff-davis tttt aaaaaaa1 0000000", "it was committed by geoff-davis, not by GitHub"),
        # GitHub's merge, but of another head
        ("web-flow tttt bbbbbbb2 0000000", "its first parent bbbbbbb is not the reviewed commit"),
        ("web-flow tttt aaaaaaa1", "it has 1 parents, not two"),  # not a merge
        # GitHub's merge with a tree the clean merge lacks
        ("web-flow eeee aaaaaaa1 0000000", "its tree is not the clean merge of its parents"),
    ],
)
def test_a_push_right_after_an_update_is_not_taken_for_it(
    commit: str, why: str, capsys: pytest.CaptureFixture[str]
) -> None:  # GH-005
    fake = Fake([view("BEHIND"), view("CLEAN", head="ccccccc3")], commits={"ccccccc3": commit})
    assert go(fake, "--head", "aaaaaaa1") == 1
    assert not any(c[:2] == ["pr", "merge"] for c in fake.calls)
    assert f"or GitHub's update of it: {why}" in capsys.readouterr().out


def test_a_pinned_head_that_never_matched_stops_without_merging() -> None:
    fake = Fake([view("CLEAN", head="ddddddd4")])
    assert go(fake, "--head", "aaaaaaa1") == 1
    assert acts(fake) == []


def test_an_update_whose_clean_merge_conflicts_is_not_accepted(
    capsys: pytest.CaptureFixture[str],
) -> None:  # GH-005
    fake = Fake([view("BEHIND"), view("CLEAN", head="ccccccc3")], commits=UPDATE)
    fake.merge_conflict = True  # so GitHub's merge had a hand-made resolution
    assert go(fake, "--head", "aaaaaaa1") == 1
    assert not any(c[:2] == ["pr", "merge"] for c in fake.calls)
    assert "aaaaaaa and 0000000 conflict" in capsys.readouterr().out


@pytest.mark.parametrize("call", ["commit", "compare", "fetch", "merge-tree"])
def test_an_update_is_checked_again_when_a_lookup_fails(
    call: str, capsys: pytest.CaptureFixture[str]
) -> None:
    fake = Fake(
        [
            view("BEHIND"),
            *[view("CLEAN", head="ccccccc3")] * 3,
            view("CLEAN", head="ccccccc3", state="MERGED"),
        ],
        commits=UPDATE,
    )
    fake.fails[call] = 2  # a network error twice, then the lookup works
    assert go(fake, "--head", "aaaaaaa1") == 0
    assert [
        "pr",
        "merge",
        "7",
        "--repo",
        mwg.REPO,
        "--squash",
        "--match-head-commit",
        "ccccccc3",
    ] in fake.calls
    out = capsys.readouterr().out
    assert "wait: could not check it is GitHub's update" in out
    assert "fatal: network down (1 of 5 tries)" in out


def test_an_update_that_can_never_be_checked_stops_without_merging(
    capsys: pytest.CaptureFixture[str],
) -> None:
    fake = Fake([view("BEHIND"), view("CLEAN", head="ccccccc3")], commits=UPDATE)
    fake.fails["fetch"] = 99
    assert go(fake, "--head", "aaaaaaa1") == 1
    assert not any(c[:2] == ["pr", "merge"] for c in fake.calls)
    # The update's parents only; the approval's fetch of main's tip comes first.
    assert sum(c[:2] == ["git", "fetch"] and "1234567" not in c for c in fake.calls) == mwg.LOOKS
    out = capsys.readouterr().out
    assert "stop: head is not the reviewed commit aaaaaaa or GitHub's update of it" in out
    assert "could not fetch aaaaaaa and 0000000: fatal: network down (5 of 5 tries)" in out


def test_a_head_seen_before_any_update_says_so(capsys: pytest.CaptureFixture[str]) -> None:
    assert go(Fake([view("CLEAN", head="ddddddd4")]), "--head", "aaaaaaa1") == 1
    assert "no update from main was asked for" in capsys.readouterr().out


def test_a_retargeted_pull_request_stops_without_merging() -> None:  # GH-008
    fake = Fake([view("BLOCKED"), dict(view("CLEAN"), baseRefName="release")])
    assert go(fake, "--head", "aaaaaaa1") == 1
    assert not any(c[:2] == ["pr", "merge"] for c in fake.calls)


def test_the_printed_local_cleanup_keeps_newer_commits(
    capsys: pytest.CaptureFixture[str],
) -> None:  # GH-007
    assert go(Fake([view("CLEAN", state="MERGED")])) == 0
    out = capsys.readouterr().out
    assert "git update-ref -d refs/heads/task aaaaaaa1" in out
    assert "branch -D" not in out


def test_the_printed_local_cleanup_quotes_the_branch(
    capsys: pytest.CaptureFixture[str],
) -> None:  # GH-009
    name = "x;touch-y$(id)`z`'q'&w"  # git allows it (git check-ref-format --branch)
    assert go(Fake([dict(view("CLEAN", state="MERGED"), headRefName=name)])) == 0
    out = capsys.readouterr().out
    command = re.search(r"then (git update-ref .*?), which", out)
    assert command is not None
    assert shlex.split(command.group(1)) == [
        "git",
        "update-ref",
        "-d",
        f"refs/heads/{name}",
        "aaaaaaa1",
    ]


FAILED_QUALITY = [{"name": "quality", "status": "COMPLETED", "conclusion": "FAILURE"}]


@pytest.mark.parametrize(
    ("seen", "reason"),
    [
        (
            view("BLOCKED", head="ccccccc3", checks=FAILED_QUALITY),
            "checks did not pass: quality (failure)",
        ),
        (view("DIRTY", head="ccccccc3"), "conflicts with main"),
        (view("CLEAN", head="ccccccc3", state="CLOSED"), "the pull request is closed"),
    ],
)
def test_a_stop_on_an_updated_head_stands_while_lookups_fail(
    seen: dict, reason: str, capsys: pytest.CaptureFixture[str]
) -> None:  # UC-01
    fake = Fake([view("BEHIND"), seen, view("CLEAN", head="ccccccc3")], commits=UPDATE)
    fake.fails["fetch"] = 99
    assert go(fake, "--head", "aaaaaaa1") == 1
    assert not any(c[:2] == ["pr", "merge"] for c in fake.calls)
    assert f"ccccccc stop: {reason}" in capsys.readouterr().out


MERGE_CALL = ["pr", "merge", "7", "--repo", mwg.REPO, "--squash", "--match-head-commit", "aaaaaaa1"]


def test_a_refused_merge_is_reported_and_tried_again(capsys: pytest.CaptureFixture[str]) -> None:
    fake = Fake([view("CLEAN"), view("CLEAN"), view("CLEAN", state="MERGED")])
    fake.fails["merge"] = 1  # main moved between the look and the merge, say
    assert go(fake, "--head", "aaaaaaa1") == 0
    assert fake.calls.count(MERGE_CALL) == 2
    assert "#7 merge refused (1 of 5): fatal: network down" in capsys.readouterr().out


def test_a_merge_refused_again_and_again_stops(capsys: pytest.CaptureFixture[str]) -> None:
    fake = Fake([view("CLEAN")])
    fake.fails["merge"] = 99
    assert go(fake, "--head", "aaaaaaa1") == 1
    assert fake.calls.count(MERGE_CALL) == mwg.LOOKS
    assert "merge refused (5 of 5)" in capsys.readouterr().out


def test_a_refused_update_is_asked_again() -> None:
    fake = Fake(
        [
            view("BEHIND"),
            view("BEHIND"),
            view("CLEAN", head="ccccccc3"),
            view("CLEAN", head="ccccccc3", state="MERGED"),
        ],
        commits=UPDATE,
    )
    fake.fails["update"] = 1
    assert go(fake, "--head", "aaaaaaa1") == 0
    assert fake.calls.count(update_call()) == 2


def test_an_update_whose_request_failed_but_went_through_is_still_recognised() -> None:
    fake = Fake(
        [
            view("BEHIND"),
            view("CLEAN", head="ccccccc3"),
            view("CLEAN", head="ccccccc3", state="MERGED"),
        ],
        commits=UPDATE,
    )
    fake.fails["update"] = 1  # the reply was lost, but GitHub made the update
    assert go(fake, "--head", "aaaaaaa1") == 0
    assert [
        "pr",
        "merge",
        "7",
        "--repo",
        mwg.REPO,
        "--squash",
        "--match-head-commit",
        "ccccccc3",
    ] in fake.calls


def test_a_failed_fetch_is_reported_by_its_error_line_not_gits_advice() -> None:
    stderr = (
        "ssh: connect to host github.com port 22: Connection timed out\n"
        "fatal: Could not read from remote repository.\n\n"
        "Please make sure you have the correct access rights\nand the repository exists.\n"
    )
    e = subprocess.CalledProcessError(128, ["git", "fetch"], "", stderr)
    assert mwg._failure(e) == "ssh: connect to host github.com port 22: Connection timed out"
    plain = subprocess.CalledProcessError(1, ["gh"], "", "HTTP 405: not mergeable\n")
    assert mwg._failure(plain) == "HTTP 405: not mergeable"


def test_refusals_count_across_waiting_looks() -> None:  # MR-01
    fake = Fake([view("CLEAN"), view("BLOCKED")] * 6)
    fake.fails["merge"] = 99  # refused every time; the waits between are no success
    assert go(fake, "--head", "aaaaaaa1") == 1
    assert fake.calls.count(MERGE_CALL) == mwg.LOOKS


def test_an_update_seen_to_go_through_counts_as_a_request_that_did() -> None:  # MR-01
    fake = Fake(
        [
            *[view("BEHIND")] * 4,
            *[view("CLEAN", head="ccccccc3")] * 2,
            view("CLEAN", head="ccccccc3", state="MERGED"),
        ],
        commits=UPDATE,
    )
    fake.fails["update"] = 4  # four replies lost, the last request made by GitHub
    fake.fails["merge"] = 1
    assert go(fake, "--head", "aaaaaaa1") == 0
    assert (
        fake.calls.count(
            ["pr", "merge", "7", "--repo", mwg.REPO, "--squash", "--match-head-commit", "ccccccc3"]
        )
        == 2
    )


# The standing approval's guards (#260 to #264). Made-up pull requests throughout.

MERGED = view("CLEAN", state="MERGED")


def merged_calls(fake: Fake) -> list[list[str]]:
    return [c for c in fake.calls if c[:2] == ["pr", "merge"]]


def test_head_is_required() -> None:  # 260
    with pytest.raises(SystemExit):
        mwg.main(["7"], gh=Fake([view("CLEAN")]).gh, sh=Fake([view("CLEAN")]).sh)


@pytest.mark.parametrize(
    ("change", "why"),
    [
        ({"isCrossRepository": True}, "its branch is in a fork"),
        ({"author": {"login": "someone-else"}}, "it was opened by someone-else"),
        ({"author": None}, "it was opened by ?"),
        ({"baseRefName": "release"}, "it targets release, not main"),  # 262
    ],
)
def test_other_pull_requests_are_refused_before_anything_else(
    change: dict, why: str, capsys: pytest.CaptureFixture[str]
) -> None:  # 260, 262
    fake = Fake([dict(view("CLEAN"), **change)])
    assert go(fake) == 1
    # Not even the approval is looked up: only the view, and the clone's config read at the start.
    assert all(c[:2] in (["pr", "view"], ["git", "config"]) for c in fake.calls)
    assert f"stop: not merged on the standing approval: {why}" in capsys.readouterr().out


@pytest.mark.parametrize("login", ["app/dependabot", "dependabot[bot]"])
def test_dependabots_pull_request_needs_no_review_line(login: str) -> None:  # 260, 264
    fake = Fake([dict(view("CLEAN"), author={"login": login}), MERGED])
    fake.files = ["pyproject.toml", "uv.lock"]
    assert go(fake) == 0
    assert merged_calls(fake)


@pytest.mark.parametrize(
    ("result", "shown"),
    [("SKIPPED", "skipped"), ("NEUTRAL", "neutral"), ("STALE", "stale"), ("FAILURE", "failure")],
)
def test_a_check_that_did_not_succeed_stops_even_when_github_says_clean(
    result: str, shown: str, capsys: pytest.CaptureFixture[str]
) -> None:  # 261
    checks = [OK, {"name": "test (3.15)", "status": "COMPLETED", "conclusion": result}]
    fake = Fake([view("CLEAN", checks=checks)])
    assert go(fake) == 1
    assert not merged_calls(fake)
    assert f"test (3.15) ({shown})" in capsys.readouterr().out


def test_a_running_check_or_pending_status_is_waited_for() -> None:  # 261
    running = [{"name": "x", "status": "IN_PROGRESS", "conclusion": None}]
    assert mwg.failed_checks(view("BLOCKED", checks=running)) == []
    assert mwg.failed_checks(view("BLOCKED", checks=[{"context": "c", "state": "PENDING"}])) == []


@pytest.mark.parametrize(
    ("jobs", "why"),
    [
        ([("quality", "completed", "success")], "0 jobs named 'test (3.15)', not one"),
        (
            [("quality", "completed", "success"), ("test (3.15)", "completed", "skipped")],
            "test (3.15) ended in skipped",
        ),
        (
            [
                ("quality", "completed", "success"),
                ("quality", "completed", "success"),
                ("test (3.15)", "completed", "success"),
            ],
            "2 jobs named 'quality', not one",
        ),
    ],
)
def test_the_required_jobs_must_each_pass_once_in_the_ci_run(
    jobs: list, why: str, capsys: pytest.CaptureFixture[str]
) -> None:  # 261
    fake = Fake([view("CLEAN")])
    fake.runs = {"aaaaaaa1": [ci_run("aaaaaaa1", jobs)]}
    assert go(fake) == 1
    assert not merged_calls(fake)
    assert why in capsys.readouterr().out


def test_a_required_job_still_running_is_waited_for() -> None:  # 261
    fake = Fake([view("CLEAN"), view("CLEAN"), MERGED])
    running = [("quality", "completed", "success"), ("test (3.15)", "in_progress", None)]
    fake.runs = {"aaaaaaa1": [ci_run("aaaaaaa1", running)]}
    first = fake.gh

    def gh(args: list[str]) -> str:  # the job finishes after the first look at it
        out = first(args)
        if "/jobs" in " ".join(args):
            fake.runs = None
        return out

    fake.gh = gh  # type: ignore[method-assign]
    assert go(fake) == 0
    assert len(merged_calls(fake)) == 1


@pytest.mark.parametrize(
    "other",
    [
        {"event": "push"},
        {"path": ".github/workflows/other.yml"},
        {"head_repository": {"full_name": "someone/fork"}},
        {"head_sha": "bbbbbbb2"},
    ],
)
def test_only_ci_runs_of_this_repository_on_the_head_count(other: dict) -> None:  # 261
    fake = Fake([view("CLEAN")])
    fake.runs = {"aaaaaaa1": [ci_run("aaaaaaa1", **other)]}
    assert go(fake, "--timeout-min", "1") == 3  # waits for a run that counts, then times out
    assert not merged_calls(fake)


def test_the_latest_ci_run_is_the_one_that_counts() -> None:  # 261
    failed = [("quality", "completed", "failure"), ("test (3.15)", "completed", "success")]
    fake = Fake([view("CLEAN"), MERGED])
    fake.runs = {"aaaaaaa1": [ci_run("aaaaaaa1"), ci_run("aaaaaaa1", failed, id=101, run_number=2)]}
    assert go(fake) == 1
    fake = Fake([view("CLEAN"), MERGED])
    fake.runs = {"aaaaaaa1": [ci_run("aaaaaaa1", failed), ci_run("aaaaaaa1", id=101, run_number=2)]}
    assert go(fake) == 0


def test_a_clean_head_without_main_in_it_is_updated_not_merged() -> None:  # 262
    fake = Fake(
        [
            view("CLEAN"),
            view("CLEAN", head="ccccccc3"),
            view("CLEAN", head="ccccccc3", state="MERGED"),
        ],
        commits=UPDATE,
    )
    fake.compare["main"] = "diverged"  # compare/main...aaaaaaa1: main is not in the head

    first = fake.gh

    def gh(args: list[str]) -> str:
        if is_update(args[1:]):
            fake.compare["main"] = "ahead"  # GitHub's update brings main in
        return first(args)

    fake.gh = gh  # type: ignore[method-assign]
    assert go(fake) == 0
    assert update_call() in fake.calls
    assert merged_calls(fake) == [
        ["pr", "merge", "7", "--repo", mwg.REPO, "--squash", "--match-head-commit", "ccccccc3"]
    ]


def test_every_call_names_this_repository() -> None:  # 263
    fake = Fake(
        [
            view("BEHIND"),
            view("CLEAN", head="ccccccc3"),
            view("CLEAN", head="ccccccc3", state="MERGED"),
        ],
        commits=UPDATE,
    )
    assert go(fake) == 0
    for c in fake.calls:
        if c[0] == "git":
            assert "origin" not in c
            if c[1] in ("push", "fetch", "ls-remote"):
                assert mwg.URL in c
        elif c[0] == "api":
            assert any(a.startswith(f"repos/{mwg.REPO}/") for a in c), c
        else:
            assert c[c.index("--repo") + 1] == mwg.REPO, c


def test_gh_runs_without_gh_repo_or_gh_host(monkeypatch: pytest.MonkeyPatch) -> None:  # 263
    monkeypatch.setenv("GH_REPO", "someone/else")
    monkeypatch.setenv("GH_HOST", "example.com")
    seen: dict = {}

    def fake_run(args: list[str], **kw: object) -> subprocess.CompletedProcess:
        seen[args[0]] = kw.get("env")
        return subprocess.CompletedProcess(args, 0, "", "")

    monkeypatch.setattr(mwg.subprocess, "run", fake_run)
    mwg.run([mwg.GH, "pr", "view", "7"])
    mwg.run(["git", "status"])
    monkeypatch.setenv("GIT_CONFIG_PARAMETERS", "'url.x.insteadof'='y'")
    mwg.run(["git", "status"])
    env = seen[mwg.GH]
    assert "GH_REPO" not in env and "GH_HOST" not in env and "PATH" in env
    git = seen["git"]  # MG-06: git, and the gh it runs for credentials, get the same pinning
    assert "GH_REPO" not in git and "GH_HOST" not in git and "GIT_CONFIG_PARAMETERS" not in git
    assert git["GIT_CONFIG_GLOBAL"] == mwg.os.devnull and git["GIT_CONFIG_NOSYSTEM"] == "1"


ACCEPTED = """# Review: task

## Handoff, round 1

- Tree: `1111111111111111111111111111111111111111`

## Verdict, task-1, round 1

Changes required for task-1, round 1.

## Handoff, round 2

- Tree: `2222222222222222222222222222222222222222`

## Verdict, task-1, round 2

Accepted for task-1, round 2.
"""
REVIEWED = "Closes #1.\n\nReview: plans/task_review.md\n"


def reviewed(text: str = ACCEPTED, **kw: object) -> Fake:
    fake = Fake([dict(view("CLEAN"), body=REVIEWED), MERGED], **kw)  # type: ignore[arg-type]
    fake.files = ["src/x.py", "plans/task_review.md"]  # not exempt: the review must carry it
    fake.blobs["aaaaaaa1:plans/task_review.md"] = text
    return fake


def test_a_reviewed_change_merges_when_its_accepted_tree_matches() -> None:  # 264
    fake = reviewed()
    assert go(fake) == 0
    assert merged_calls(fake)
    diff = next(c for c in fake.calls if c[:3] == ["git", "diff", "--quiet"])
    # From the repository's top, wherever the script runs (MG-01).
    assert diff[3:] == ["2" * 40, "aaaaaaa1", "--", ":(top)", ":(top,exclude)plans/task_review.md"]


@pytest.mark.parametrize(
    ("text", "why"),
    [
        (ACCEPTED.rsplit("## Verdict", 1)[0], "its last verdict is changes required"),
        ("# Review: task\n\n## Handoff, round 1\n", "it has no verdict"),
        (
            ACCEPTED.replace("- Tree: `2222222222222222222222222222222222222222`\n", "").replace(
                "- Tree: `1111111111111111111111111111111111111111`\n", ""
            ),
            "no round before its accepted verdict recorded a Tree: line",
        ),
        ("- Tree: " + "3" * 40 + "\n- Verdict: accepted\n", ""),  # the template's form
        ("- Verdict: accepted | changes required\n", "it has no verdict"),  # the bare template
    ],
)
def test_the_review_files_last_verdict_decides(
    text: str, why: str, capsys: pytest.CaptureFixture[str]
) -> None:  # 264
    fake = reviewed(text)
    assert go(fake) == (1 if why else 0)
    if why:
        assert not merged_calls(fake)
        assert f"standing approval: plans/task_review.md: {why}" in capsys.readouterr().out


def test_a_head_that_is_not_the_accepted_snapshot_stops(capsys: pytest.CaptureFixture[str]) -> None:
    fake = reviewed()  # 264
    fake.differs = ["src/x.py"]  # changed after the review accepted it
    assert go(fake) == 1
    assert not merged_calls(fake)
    assert "aaaaaaa is not the accepted snapshot (tree 2222222): it differs in src/x.py" in (
        capsys.readouterr().out
    )


def test_a_review_file_missing_from_the_head_stops(capsys: pytest.CaptureFixture[str]) -> None:
    fake = reviewed()  # 264
    fake.blobs.clear()
    assert go(fake) == 1
    assert "plans/task_review.md is not in aaaaaaa" in capsys.readouterr().out


def test_two_review_lines_stop(capsys: pytest.CaptureFixture[str]) -> None:  # 264
    fake = reviewed()
    fake.views[0]["body"] = REVIEWED + "Review: plans/other_review.md\n"
    assert go(fake) == 1
    assert "more than one Review: line" in capsys.readouterr().out


def test_an_unreviewed_change_outside_the_exempt_paths_stops(
    capsys: pytest.CaptureFixture[str],
) -> None:  # 264
    fake = Fake([view("CLEAN")])
    fake.files = ["docs/guide.md", "src/bike_safety_ca/x.py"]  # or a rename's old side
    assert go(fake) == 1
    assert not merged_calls(fake)
    assert (
        "no Review: line and not every changed file is exempt from review (src/bike_safety_ca/x.py)"
        in (capsys.readouterr().out)
    )


def test_the_approval_is_looked_up_again_when_a_call_fails() -> None:  # 264
    fake = reviewed()
    fake.views = [dict(view("CLEAN"), body=REVIEWED)] * 3 + [MERGED]
    fake.fails["show"] = 2
    assert go(fake) == 0
    fake = Fake([view("CLEAN")])
    fake.fails["merge-base"] = 99
    assert go(fake) == 1
    assert not merged_calls(fake)


@pytest.mark.parametrize(
    ("paths", "ok"),
    [
        (["docs/guide.md", "docs/demo/crash_movement_map.html"], True),
        (["plans/x.md", "README.md"], True),
        (["uv.lock"], True),
        (["uv.lock", "docs/guide.md"], False),  # uv.lock only alone
        (["AGENTS.md"], False),
        (["CLAUDE.md"], False),
        (["docs/AGENTS.md"], False),
        (["src/x.py"], False),
        ([], False),
    ],
)
def test_exempt_paths(paths: list[str], ok: bool) -> None:  # 264
    assert mwg.exempt(paths) is ok


# Round 2 of the review of the guards (MG-01 to MG-09).


def _git(repo: Path, *args: str) -> str:
    return mwg.run(["git", "-C", str(repo), *args]).strip()


def test_the_accepted_tree_is_compared_from_the_top_wherever_it_runs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:  # MG-01, with a real git repository of made-up files
    repo = tmp_path / "r"
    (repo / "docs").mkdir(parents=True)
    (repo / "plans").mkdir()
    (repo / "app.py").write_text("x = 1\n")
    (repo / "docs" / "a.md").write_text("a\n")
    (repo / "plans" / "t_review.md").write_text("draft\n")
    _git(repo, "init", "-q")
    _git(repo, "add", "-A")
    tree = _git(repo, "write-tree")
    (repo / "app.py").write_text("x = 2\n")  # changed after the review
    (repo / "plans" / "t_review.md").write_text(f"- Tree: {tree}\n- Verdict: accepted\n")
    _git(repo, "add", "-A")
    env = ["-c", "user.name=t", "-c", "user.email=t@example.org"]
    mwg.run(["git", "-C", str(repo), *env, "commit", "-q", "-m", "x"])
    head = _git(repo, "rev-parse", "HEAD")
    monkeypatch.chdir(repo / "docs")  # where the old "-- ." saw only docs/

    def sh(args: list[str]) -> str:
        return "" if "fetch" in args else mwg.run(args)

    view_ = {"body": "Review: plans/t_review.md", "author": {"login": "geoff-davis"}}
    assert "it differs in app.py" in mwg.not_approved(view_, head, Fake([]).gh, sh)


def test_a_merged_pull_request_not_on_this_approval_keeps_its_branch(
    capsys: pytest.CaptureFixture[str],
) -> None:  # MG-02
    for other in ({"author": {"login": "someone-else"}}, {"headRefOid": "ddddddd4"}):
        fake = Fake([dict(MERGED, **other)])
        assert go(fake) == 1
        assert acts(fake) == []
    assert "the branch is left alone" in capsys.readouterr().out


@pytest.mark.parametrize(
    "check",
    [
        {"name": "lint", "status": "IN_PROGRESS", "conclusion": None},
        {"context": "legacy", "state": "PENDING"},
    ],
)
def test_a_running_check_waits_even_when_github_says_clean(check: dict) -> None:  # MG-03
    fake = Fake([view("CLEAN", checks=[OK, check])])
    assert go(fake, "--timeout-min", "1") == 3
    assert acts(fake) == []


@pytest.mark.parametrize(
    ("run", "code", "why"),
    [
        ({"status": "in_progress", "conclusion": None}, 3, "is in_progress"),
        ({"status": "queued", "conclusion": None, "_jobs": []}, 3, "is queued"),
        ({"conclusion": "failure"}, 1, "ended in failure"),
    ],
)
def test_the_ci_runs_own_state_counts(
    run: dict, code: int, why: str, capsys: pytest.CaptureFixture[str]
) -> None:  # MG-04
    fake = Fake([view("CLEAN")])
    fake.runs = {"aaaaaaa1": [ci_run("aaaaaaa1", **run)]}
    assert go(fake, "--timeout-min", "1") == code
    assert acts(fake) == []
    assert why in capsys.readouterr().out


def test_unread_jobs_are_waited_for(capsys: pytest.CaptureFixture[str]) -> None:  # MG-04
    fake = Fake([view("CLEAN")])
    fake.total = 3  # one more job than the pages held
    assert go(fake, "--timeout-min", "1") == 3
    assert acts(fake) == []
    assert "read 2 of CI run 100's jobs, not all" in capsys.readouterr().out


def test_an_update_names_the_head_it_checked() -> None:  # MG-05
    fake = Fake([view("BEHIND")])
    go(fake, "--timeout-min", "1")
    assert update_call("aaaaaaa1") in fake.calls


def test_a_clone_that_rewrites_addresses_stops_at_once(
    capsys: pytest.CaptureFixture[str],
) -> None:  # MG-06
    fake = Fake([view("CLEAN")])
    fake.rewrites = "url.https://example.org/.insteadof https://github.com/\n"
    assert go(fake) == 1
    assert fake.calls == [["git", "config", "--includes", "--get-regexp", r"^url\..*insteadof$"]]
    assert "rewrites addresses (url.https://example.org/.insteadof)" in capsys.readouterr().out


def test_no_merge_when_the_deadline_passes_during_the_lookups() -> None:  # MG-07
    fake = Fake([view("CLEAN")])
    # The fake clock moves 30 s a reading: the loop's reading is in time, the one
    # just before the merge, after the CI and main lookups, is not.
    assert go(fake, "--timeout-min", "0.5") == 3
    assert acts(fake) == []


def test_a_failing_approval_diff_is_tried_again_not_taken_for_a_missing_tree() -> None:  # MG-08
    fake = reviewed()
    fake.views = [dict(view("CLEAN"), body=REVIEWED)] * 3 + [MERGED]
    fake.fails["diff"] = 2  # git failed twice (exit 128), then answered
    assert go(fake) == 0
    fake = reviewed()
    fake.views = [dict(view("CLEAN"), body=REVIEWED)]
    fake.fails["diff"] = 99
    assert go(fake) == 1
    assert acts(fake) == []


def test_the_exempt_paths_are_the_pinned_heads_own() -> None:  # MG-09
    fake = Fake([view("CLEAN", head="aaaaaaa1"), MERGED])
    assert go(fake) == 0
    assert ["git", "merge-base", "1234567", "aaaaaaa1"] in fake.calls
    assert [
        "git",
        "diff",
        "--name-only",
        "--no-renames",
        "-z",
        "fork000",
        "aaaaaaa1",
        "--",
        ":(top)",
    ] in (fake.calls)
    assert not any(any("/files" in a for a in c) for c in fake.calls)  # never the PR's current list


def test_a_pull_request_found_merged_keeps_its_branch_without_an_approval(
    capsys: pytest.CaptureFixture[str],
) -> None:  # MG-02: started after the merge, the approval is still checked
    fake = Fake([MERGED])
    fake.files = ["scripts/main.py"]  # not exempt, and the body has no Review: line
    assert go(fake) == 1
    assert acts(fake) == []
    out = capsys.readouterr().out
    assert "merged, but not on this approval" in out and "scripts/main.py" in out
    fake = Fake([MERGED])  # an exempt change found merged is still cleaned up
    assert go(fake) == 0
    assert len(deletions(fake)) == 1


def _rewriting_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "r"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "url.https://example.org/.insteadOf", "https://github.com/")
    return repo


def test_rewrite_rules_and_git_read_the_same_config(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:  # MG-06, with real git repositories and no network
    empty = tmp_path / "empty.cfg"
    empty.write_text("")
    monkeypatch.setenv("GIT_CONFIG", str(empty))
    monkeypatch.setenv("GIT_COMMON_DIR", str(tmp_path / "nowhere"))
    monkeypatch.chdir(_rewriting_repo(tmp_path))
    assert mwg.rewrite_rules(mwg.run) == "url.https://example.org/.insteadof"
    assert mwg.run(["git", "ls-remote", "--get-url", mwg.URL]).startswith("https://example.org/")
    # A rule passed in the environment is dropped both by the look and by git itself.
    clean = tmp_path / "c"
    clean.mkdir()
    _git(clean, "init", "-q")
    monkeypatch.chdir(clean)
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "url.https://example.org/.insteadOf")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "https://github.com/")
    monkeypatch.setenv(
        "GIT_CONFIG_PARAMETERS", "'url.https://example.org/.insteadof'='https://github.com/'"
    )
    assert mwg.rewrite_rules(mwg.run) == ""
    assert mwg.run(["git", "ls-remote", "--get-url", mwg.URL]).strip() == mwg.URL


def test_an_exempt_path_with_any_characters_is_exempt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:  # MG-09, with a real git repository of made-up files
    repo = tmp_path / "r"
    (repo / "docs").mkdir(parents=True)
    (repo / "docs" / "a.md").write_text("a\n")
    env = ["-c", "user.name=t", "-c", "user.email=t@example.org"]
    _git(repo, "init", "-q")
    _git(repo, "add", "-A")
    mwg.run(["git", "-C", str(repo), *env, "commit", "-q", "-m", "base"])
    base = _git(repo, "rev-parse", "HEAD")
    (repo / "docs" / 'café "x".md').write_text("b\n")
    _git(repo, "add", "-A")
    mwg.run(["git", "-C", str(repo), *env, "commit", "-q", "-m", "docs"])
    head = _git(repo, "rev-parse", "HEAD")
    monkeypatch.chdir(repo)

    def sh(args: list[str]) -> str:
        if "ls-remote" in args:
            return f"{base}\trefs/heads/main\n"
        return "" if "fetch" in args else mwg.run(args)

    view_ = {"body": "", "author": {"login": "geoff-davis"}}
    assert mwg.not_approved(view_, head, Fake([]).gh, sh) == ""
    (repo / "café.py").write_text("x = 1\n")
    _git(repo, "add", "-A")
    mwg.run(["git", "-C", str(repo), *env, "commit", "-q", "-m", "code"])
    head = _git(repo, "rev-parse", "HEAD")
    assert "(café.py)" in mwg.not_approved(view_, head, Fake([]).gh, sh)


@pytest.mark.parametrize("state", ["CLEAN", "BEHIND"])
def test_a_pull_request_retargeted_during_the_lookups_gets_no_request(
    state: str, capsys: pytest.CaptureFixture[str]
) -> None:  # MG-10
    moved = dict(view(state), baseRefName="release")
    fake = Fake([view(state), moved])
    fake.recheck = moved  # retargeted while CI and main were looked up
    assert go(fake) == 1
    assert acts(fake) == []
    out = capsys.readouterr().out
    assert "not sent: it targets release, not main; looking again" in out


def test_a_head_that_moves_during_the_lookups_gets_no_request() -> None:  # MG-10
    fake = Fake([view("CLEAN")])
    fake.recheck = view("CLEAN", head="ddddddd4")
    assert go(fake, "--timeout-min", "2") == 3
    assert acts(fake) == []


@pytest.mark.parametrize("state", ["CLEAN", "BEHIND"])
def test_no_request_when_the_last_read_crosses_the_deadline(state: str) -> None:  # MG-07
    fake = Fake([view(state)])
    t = [0.0]

    def gh(args: list[str]) -> str:
        if args[-1] == mwg.RECHECK:
            t[0] += 61  # the read just before the request answers after a minute
        return fake.gh(args)

    code = mwg.main(
        ["7", "--head", "aaaaaaa1", "--timeout-min", "1"],
        gh=gh,
        sh=fake.sh,
        sleep=lambda s: None,
        now=lambda: t[0],
    )
    assert code == 3
    assert acts(fake) == []


def test_a_path_that_is_not_utf8_is_judged_not_a_crash(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:  # MG-09, with a real git repository of made-up files
    repo = tmp_path / "r"
    (repo / "docs").mkdir(parents=True)
    (repo / "docs" / "a.md").write_text("a\n")
    env = ["-c", "user.name=t", "-c", "user.email=t@example.org"]
    _git(repo, "init", "-q")
    _git(repo, "add", "-A")
    mwg.run(["git", "-C", str(repo), *env, "commit", "-q", "-m", "base"])
    base = _git(repo, "rev-parse", "HEAD")
    monkeypatch.chdir(repo)

    def commit(name: bytes) -> str:
        Path(os.fsdecode(name)).write_text("b\n")
        _git(repo, "add", "-A")
        mwg.run(["git", "-C", str(repo), *env, "commit", "-q", "-m", "x"])
        return _git(repo, "rev-parse", "HEAD")

    def sh(args: list[str]) -> str:
        if "ls-remote" in args:
            return f"{base}\trefs/heads/main\n"
        return "" if "fetch" in args else mwg.run(args)

    view_ = {"body": "", "author": {"login": "geoff-davis"}}
    assert mwg.not_approved(view_, commit(b"docs/synthetic-\xff.md"), Fake([]).gh, sh) == ""
    why = mwg.not_approved(view_, commit(b"synthetic-\xff.py"), Fake([]).gh, sh)
    assert "(synthetic-�.py)" in why


class Graph:
    """git for the merged-main rule: each commit's parents and tree, the commits whose
    files are the accepted tree's, main's commits, parent pairs that conflict, and
    whether a file the pull request changes differs from the reviewed commit."""

    def __init__(
        self,
        parents: dict[str, list[str]],
        trees: dict[str, str],
        reviewed: set[str],
        on_main: set[str],
        conflict: set[tuple[str, str]] | None = None,
        differs: bool = False,
    ) -> None:
        self.parents, self.trees, self.reviewed, self.on_main = parents, trees, reviewed, on_main
        self.conflict, self.differs = conflict or set(), differs
        self.calls: list[list[str]] = []

    def __call__(self, args: list[str]) -> str:
        if args[: len(mwg.GIT)] == mwg.GIT:
            args = ["git", *args[len(mwg.GIT) :]]
        self.calls.append(args)
        no = subprocess.CalledProcessError(1, args, "", "")
        if args[:2] == ["git", "ls-remote"]:
            return "1234567\trefs/heads/main\n"
        if args[:3] == ["git", "diff", "--quiet"] and args[3] == "2" * 40:
            if args[4] in self.reviewed:
                return ""
            raise no
        if args[:3] == ["git", "diff", "--quiet"]:
            if self.differs:
                raise no
            return ""
        if args[:3] == ["git", "rev-list", "--parents"]:
            return " ".join([args[-1], *self.parents.get(args[-1], [])]) + "\n"
        if args[:3] == ["git", "merge-base", "--is-ancestor"]:
            if args[3] in self.on_main:
                return ""
            raise no
        if args[:2] == ["git", "merge-base"]:
            return "fork000\n"
        if args[:2] == ["git", "merge-tree"]:
            if (args[3], args[4]) in self.conflict:
                raise no
            return f"clean-{args[3]}-{args[4]}\n"
        if args[:2] == ["git", "rev-parse"]:
            return self.trees[args[2].removesuffix("^{tree}")] + "\n"
        if args[:4] == ["git", "diff", "--name-only", "--no-renames"]:
            return "src/x.py\0plans/task_review.md\0"
        return ""  # fetch


SCOPE = ["--", ":(top)", ":(top,exclude)plans/task_review.md"]


_DEFAULTS: dict = {
    "parents": {"m2": ["m1", "main2"], "m1": ["r", "main1"], "r": ["base"]},
    "trees": {"m2": "clean-m1-main2", "m1": "clean-r-main1"},
    "reviewed": {"r"},
    "on_main": {"main1", "main2"},
}


def merged_main(**kw: object) -> Graph:
    """The reviewed commit r, main merged in twice: m1 = r + main1, m2 = m1 + main2."""
    return Graph(**{**_DEFAULTS, **kw})


def test_the_merged_main_rule_takes_clean_merges_of_main_after_the_reviewed_commit() -> None:
    g = merged_main()
    assert mwg.only_main_merged("2" * 40, "m2", SCOPE, g) == ""
    # Condition 1: the pull request's own files, reviewed commit against the head.
    last = next(c for c in reversed(g.calls) if c[:3] == ["git", "diff", "--quiet"])
    assert last[3:6] == ["r", "m2", "--"] and ":(top,literal)src/x.py" in last


@pytest.mark.parametrize(
    ("kw", "why"),
    [
        ({"trees": {"m2": "edited", "m1": "clean-r-main1"}}, "m2 is not the clean merge"),
        ({"conflict": {("r", "main1")}}, "m1 resolved a conflict of r and main1 by hand"),
        ({"on_main": {"main2"}}, "m1 merges main1, which is not on main"),
        ({"parents": {"m2": ["m1", "main2"], "m1": ["r"]}}, "m1 is not the reviewed files"),
        ({"reviewed": set()}, "is not the reviewed files nor a merge of main"),
        ({"differs": True}, "a file the pull request changes differs from the reviewed commit r"),
    ],
)
def test_the_merged_main_rule_refuses_anything_else(kw: dict, why: str) -> None:
    assert why in mwg.only_main_merged("2" * 40, "m2", SCOPE, merged_main(**kw))


def test_the_merged_main_rule_follows_up_to_its_limit_and_no_further() -> None:
    chain = {f"m{i}": [f"m{i + 1}", "main1"] for i in range(mwg.MERGES + 1)}
    trees = {f"m{i}": f"clean-m{i + 1}-main1" for i in range(mwg.MERGES + 1)}
    # MC-02: exactly MERGES merges after the reviewed commit pass; one more does not.
    at_limit = merged_main(parents=chain, trees=trees, reviewed={f"m{mwg.MERGES}"})
    assert mwg.only_main_merged("2" * 40, "m0", SCOPE, at_limit) == ""
    past = merged_main(parents=chain, trees=trees, reviewed={f"m{mwg.MERGES + 1}"})
    assert mwg.only_main_merged("2" * 40, "m0", SCOPE, past) == (
        f"no reviewed commit within {mwg.MERGES} merges of m0"
    )


def test_a_head_that_is_no_merge_is_refused_without_asking_github() -> None:
    # MC-01: main is looked up only once a merge needs it.
    g = merged_main(reviewed=set(), parents={})
    assert "m2 is not the reviewed files nor a merge" in mwg.only_main_merged(
        "2" * 40, "m2", SCOPE, g
    )
    assert not [c for c in g.calls if c[:2] in (["git", "ls-remote"], ["git", "fetch"])]


class MergedMain(Fake):
    """The pull request's head is the reviewed commit with main merged in (m2)."""

    def __init__(self, graph: Graph) -> None:
        super().__init__(
            [dict(view("CLEAN", head="m2"), body=REVIEWED), dict(MERGED, headRefOid="m2")]
        )
        self.graph = graph
        self.files = ["src/x.py", "plans/task_review.md"]
        self.blobs["m2:plans/task_review.md"] = ACCEPTED
        self.differs = ["config/y.yaml"]  # from main

    def sh(self, args: list[str]) -> str:
        plain = ["git", *args[len(mwg.GIT) :]] if args[: len(mwg.GIT)] == mwg.GIT else args
        graph = (
            plain[:3] in (["git", "rev-list", "--parents"], ["git", "merge-base", "--is-ancestor"])
            or plain[:2] == ["git", "merge-tree"]
            or plain[:3] == ["git", "diff", "--quiet"]
            or (plain[:2] == ["git", "rev-parse"] and plain[2].endswith("^{tree}"))
        )
        if graph:
            self.calls.append(plain)
            return self.graph(plain)
        return super().sh(args)


def test_a_head_with_main_merged_in_cleanly_merges_and_says_why(
    capsys: pytest.CaptureFixture[str],
) -> None:
    fake = MergedMain(merged_main())
    assert go(fake, "--head", "m2") == 0
    assert merged_calls(fake)
    assert "m2 approved by the merged-main rule" in capsys.readouterr().out


def test_a_head_with_an_edit_in_its_merge_of_main_stops(
    capsys: pytest.CaptureFixture[str],
) -> None:
    fake = MergedMain(merged_main(trees={"m2": "edited", "m1": "clean-r-main1"}))
    assert go(fake, "--head", "m2") == 1
    assert not merged_calls(fake)
    out = capsys.readouterr().out
    assert "m2 is not the accepted snapshot" in out and "m2 is not the clean merge" in out


def test_a_failed_lookup_of_main_is_not_taken_for_a_commit_off_main() -> None:
    # MC-03: the fetch of main's tip fails with git's status 1, before any ancestry check.
    class Failing(Graph):
        def __call__(self, args: list[str]) -> str:
            if args[: len(mwg.GIT)] == mwg.GIT and "fetch" in args:
                raise subprocess.CalledProcessError(1, args, "", "fatal: network down")
            return super().__call__(args)

    with pytest.raises(subprocess.CalledProcessError):
        mwg.only_main_merged("2" * 40, "m2", SCOPE, Failing(**_DEFAULTS))
