"""scripts/tested_tree.py: the record that lets the pre-push hook skip tests already passed."""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "tested_tree.py"
_spec = importlib.util.spec_from_file_location("tested_tree", SCRIPT)
assert _spec is not None and _spec.loader is not None
tested_tree = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tested_tree)

PASS = [sys.executable, "-c", "pass"]
FAIL = [sys.executable, "-c", "raise SystemExit(3)"]


def git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


@pytest.fixture(autouse=True)
def no_outer_git(monkeypatch: pytest.MonkeyPatch) -> None:
    """Drop GIT_* variables from the environment the tests run in.

    Git exports GIT_DIR to hooks run in a linked worktree, so under the pre-push hook
    the throwaway repositories below would otherwise act on the real repository's
    index (seen on 2026-12-08: the worktree's index was overwritten).
    """
    for name in [n for n in os.environ if n.startswith("GIT_")]:
        monkeypatch.delenv(name)


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.chdir(tmp_path)
    git("init", "-q", "-b", "main")
    git("config", "user.email", "test@example.com")
    git("config", "user.name", "Test")
    (tmp_path / ".gitignore").write_text("ignored/\n")
    (tmp_path / "a.py").write_text("x = 1\n")
    git("add", "-A")
    git("commit", "-q", "-m", "start")
    return tmp_path


def test_the_hash_follows_unstaged_edits_and_new_files_but_not_ignored_ones(repo: Path) -> None:
    start = tested_tree.tree_hash()
    assert tested_tree.tree_hash() == start
    (repo / "ignored").mkdir()
    (repo / "ignored" / "big.csv").write_text("records\n")
    assert tested_tree.tree_hash() == start
    (repo / "a.py").write_text("x = 2\n")
    edited = tested_tree.tree_hash()
    assert edited != start
    (repo / "new.py").write_text("y = 1\n")
    assert tested_tree.tree_hash() not in (start, edited)


def test_hashing_leaves_the_real_index_alone(repo: Path) -> None:
    (repo / "a.py").write_text("x = 2\n")
    (repo / "new.py").write_text("y = 1\n")
    before = git("status", "--porcelain")
    tested_tree.tree_hash()
    assert git("status", "--porcelain") == before == " M a.py\n?? new.py\n"


def test_a_passing_run_is_recorded_and_a_failing_one_is_not(repo: Path) -> None:
    assert tested_tree.main(["run", *FAIL]) == 3
    assert not tested_tree.record_path().exists()
    assert tested_tree.main(["run", *PASS]) == 0
    assert tested_tree.record_path().read_text().strip() == tested_tree.tree_hash()


def test_the_hook_skips_a_tree_that_passed_and_runs_a_changed_one(repo: Path) -> None:
    assert tested_tree.main(["run", *PASS]) == 0
    # The command would fail, so a 0 means it was skipped.
    assert tested_tree.main(["skip-if-tested", *FAIL]) == 0
    (repo / "a.py").write_text("x = 2\n")
    assert tested_tree.main(["skip-if-tested", *FAIL]) == 3
    # A commit of the tested files keeps the tree, so the push after it skips.
    assert tested_tree.main(["run", *PASS]) == 0
    git("commit", "-q", "-am", "edit")
    assert tested_tree.main(["skip-if-tested", *FAIL]) == 0


def test_each_worktree_keeps_its_own_record(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert tested_tree.main(["run", *PASS]) == 0
    other = repo.parent / (repo.name + "-other")
    git("worktree", "add", "-q", str(other), "-b", "other")
    monkeypatch.chdir(other)
    assert tested_tree.record_path().resolve() != (repo / ".git" / tested_tree.RECORD).resolve()
    assert tested_tree.main(["skip-if-tested", *FAIL]) == 3


def test_a_mode_and_a_command_are_required(repo: Path) -> None:
    assert tested_tree.main([]) == 2
    assert tested_tree.main(["run"]) == 2
    assert tested_tree.main(["fly", *PASS]) == 2


def test_flags_and_filters_do_not_hide_an_edit(repo: Path) -> None:
    (repo / "b.txt").write_text("one\n")
    (repo / ".gitattributes").write_text("*.txt text eol=lf\n")
    git("add", "-A")
    git("commit", "-q", "-m", "more")
    start = tested_tree.tree_hash()
    git("update-index", "--assume-unchanged", "a.py")
    (repo / "a.py").write_text("x = 2\n")
    after_hidden_edit = tested_tree.tree_hash()
    assert after_hidden_edit != start
    (repo / "b.txt").write_bytes(b"one\r\n")  # git would stage the same bytes
    assert tested_tree.tree_hash() != after_hidden_edit


def test_a_narrowed_run_is_not_recorded_and_a_narrowed_hook_does_not_skip(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PYTEST_ADDOPTS", "-k passing")
    assert tested_tree.main(["run", *PASS]) == 0
    assert not tested_tree.record_path().exists()
    monkeypatch.delenv("PYTEST_ADDOPTS")
    assert tested_tree.main(["run", *PASS]) == 0
    monkeypatch.setenv("PYTEST_ADDOPTS", "-k passing")
    assert tested_tree.main(["skip-if-tested", *FAIL]) == 3


def test_a_later_failure_on_the_same_files_clears_the_record(repo: Path) -> None:
    assert tested_tree.main(["run", *PASS]) == 0
    assert tested_tree.main(["run", *FAIL]) == 3
    assert tested_tree.main(["skip-if-tested", *FAIL]) == 3


def test_names_with_spaces_newlines_and_odd_bytes_are_hashed(repo: Path) -> None:  # TT-04
    for raw in (b"trailing space ", b"new\nline", b"latin\xe9"):
        path = repo / os.fsdecode(raw)
        path.write_text("one\n")
        before = tested_tree.tree_hash()
        path.write_text("two\n")
        assert tested_tree.tree_hash() != before, raw


def test_a_record_deleted_mid_lookup_means_no_record(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:  # TT-05
    assert tested_tree.main(["run", *PASS]) == 0
    real = Path.read_text

    def vanished(self: Path, *a: object, **k: object) -> str:
        if self == tested_tree.record_path():
            raise FileNotFoundError(self)
        return real(self, *a, **k)  # type: ignore[arg-type]

    monkeypatch.setattr(Path, "read_text", vanished)
    assert tested_tree.main(["skip-if-tested", *FAIL]) == 3


@pytest.mark.parametrize("name", [b"checkout ", b"checkout\r", b"checkout\xe9"])
def test_a_checkout_with_an_awkward_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: bytes
) -> None:  # TT-04
    root = tmp_path / os.fsdecode(name)
    root.mkdir()
    monkeypatch.chdir(root)
    git("init", "-q", "-b", "main")
    (root / "a.py").write_text("x = 1\n")
    assert tested_tree.main(["run", *PASS]) == 0
    assert tested_tree.main(["skip-if-tested", *FAIL]) == 0
    (root / "a.py").write_text("x = 2\n")
    assert tested_tree.main(["skip-if-tested", *FAIL]) == 3
