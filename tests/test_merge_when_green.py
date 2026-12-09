"""scripts/merge_when_green.py, with gh and git replaced by scripted answers."""

from __future__ import annotations

import importlib.util
import json
import re
import shlex
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "merge_when_green.py"
_spec = importlib.util.spec_from_file_location("merge_when_green", SCRIPT)
assert _spec is not None and _spec.loader is not None
mwg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mwg)

OK = {"name": "quality", "status": "COMPLETED", "conclusion": "SUCCESS"}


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
    }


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
        mwg.decide(view("BLOCKED", checks=checks), set())[1] == "checks failed: ci/x, test (3.12)"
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
        if call[:2] == ["pr", "view"]:
            return json.dumps(self.views.pop(0) if len(self.views) > 1 else self.views[0])
        if call[:2] == ["pr", "merge"]:
            self.broken("merge", args)
        if call[:2] == ["pr", "update-branch"]:
            self.broken("update", args)
        if call[0] == "api" and "/compare/" in call[1]:
            self.broken("compare", args)
            second = call[1].rsplit("/", 1)[1].split("...")[0]
            return self.compare.get(second, "ahead") + "\n"
        if call[0] == "api" and "/commits/" in call[1]:
            self.broken("commit", args)
            return self.commits.get(call[1].rsplit("/", 1)[1], "someone tttt 1111111") + "\n"
        return ""

    def sh(self, args: list[str]) -> str:
        self.calls.append(args)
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
            self.broken("fetch", args)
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
    return mwg.main(
        ["7", *extra], gh=fake.gh, sh=fake.sh, sleep=lambda s: None, now=lambda: next(clock)
    )


def acts(fake: Fake) -> list[list[str]]:
    return [c for c in fake.calls if c[:2] != ["pr", "view"]]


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
        ]
    )
    assert go(fake) == 0
    assert acts(fake) == [
        ["pr", "update-branch", "7"],
        ["pr", "merge", "7", "--squash", "--match-head-commit", "ccccccc3"],
        [
            "git",
            "push",
            "--quiet",
            "--force-with-lease=refs/heads/task:ccccccc3",
            "origin",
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


def test_a_forks_branch_is_left_alone() -> None:  # GH-001
    fake = Fake([dict(view("CLEAN", state="MERGED"), isCrossRepository=True)])
    assert go(fake) == 0
    assert acts(fake) == []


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
    assert all(c[:2] == ["pr", "view"] for c in fake.calls)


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
    assert go(fake, "--timeout-min", "0.5") == 0
    assert [c for c in acts(fake) if c[:2] == ["pr", "merge"]] == [
        ["pr", "merge", "7", "--squash", "--match-head-commit", "aaaaaaa1"]
    ]


UPDATE = {"ccccccc3": "web-flow tttt aaaaaaa1 0000000"}  # GitHub's merge of main into the head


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
    assert ["pr", "merge", "7", "--squash", "--match-head-commit", "ccccccc3"] in fake.calls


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
    assert ["pr", "merge", "7", "--squash", "--match-head-commit", "ccccccc3"] in fake.calls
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
    assert sum(c[:2] == ["git", "fetch"] for c in fake.calls) == mwg.LOOKS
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
        (view("BLOCKED", head="ccccccc3", checks=FAILED_QUALITY), "checks failed: quality"),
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


MERGE_CALL = ["pr", "merge", "7", "--squash", "--match-head-commit", "aaaaaaa1"]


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
    assert fake.calls.count(["pr", "update-branch", "7"]) == 2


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
    assert ["pr", "merge", "7", "--squash", "--match-head-commit", "ccccccc3"] in fake.calls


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
        fake.calls.count(["pr", "merge", "7", "--squash", "--match-head-commit", "ccccccc3"]) == 2
    )
