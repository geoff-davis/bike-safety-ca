"""scripts/gh, with a made-up gh standing in for the real one."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

WRAPPER = Path(__file__).resolve().parents[1] / "scripts" / "gh"
OLD = '#!/usr/bin/env bash\n# gh as the repository owner\'s account, whichever account gh has active:\n#     scripts/gh pr view 12\n# Several accounts are signed in on the development machine, and plain gh used\n# another one (it reported main as unprotected). A GH_TOKEN already set is kept;\n# BSC_GH_USER names another signed-in account.\nset -euo pipefail\nif [ -z "${GH_TOKEN:-}" ]; then\n    GH_TOKEN=$(gh auth token --user "${BSC_GH_USER:-geoff-davis}")\n    export GH_TOKEN\nfi\nexec gh "$@"\n'
"""scripts/gh as first merged (#185): no loop guard of its own."""
FAKE = """#!/usr/bin/env bash
if [ "$1 $2" = "auth token" ]; then echo "token-for-$4"; exit 0; fi
echo "real gh: $* token=$GH_TOKEN"
"""


def run(
    tmp_path: Path, path: list[Path], token: str | None = None
) -> subprocess.CompletedProcess[str]:
    # Only the tools the wrapper needs, so no real gh on this machine can be reached.
    tools = tmp_path / "tools"
    if not tools.exists():
        tools.mkdir()
        for name in ("bash", "grep"):
            found = shutil.which(name)
            assert found is not None
            (tools / name).symlink_to(found)
    env = {"PATH": os.pathsep.join([*map(str, path), str(tools)]), "HOME": str(tmp_path)}
    if token is not None:
        env["GH_TOKEN"] = token
    # A wrapper that called itself would never return: the timeout is the test.
    return subprocess.run(
        [str(WRAPPER), "pr", "view", "1"], env=env, capture_output=True, text=True, timeout=10
    )


@pytest.fixture
def real(tmp_path: Path) -> Path:
    where = tmp_path / "real"
    where.mkdir()
    (where / "gh").write_text(FAKE)
    (where / "gh").chmod(0o755)
    return where


def test_the_wrapper_first_on_path_still_reaches_the_real_gh(real: Path, tmp_path: Path) -> None:
    done = run(tmp_path, [WRAPPER.parent, real], token="set")
    assert done.stdout == "real gh: pr view 1 token=set\n"


def test_a_link_to_the_wrapper_first_on_path_is_skipped_too(real: Path, tmp_path: Path) -> None:
    links = tmp_path / "links"
    links.mkdir()
    (links / "gh").symlink_to(WRAPPER)
    done = run(tmp_path, [links, WRAPPER.parent, real])
    # The token comes from the real gh as well, for the owner's account.
    assert done.stdout == "real gh: pr view 1 token=token-for-geoff-davis\n"


def test_no_real_gh_is_an_error_not_a_loop(tmp_path: Path) -> None:
    done = run(tmp_path, [WRAPPER.parent], token="set")
    assert done.returncode == 127
    assert "no gh on PATH other than copies of this wrapper" in done.stderr


def test_two_worktrees_wrappers_first_on_path_do_not_call_each_other(
    real: Path, tmp_path: Path
) -> None:  # GHW-01
    copies = []
    for name in ("one", "two"):
        where = tmp_path / name / "scripts"
        where.mkdir(parents=True)
        shutil.copy2(WRAPPER, where / "gh")
        copies.append(where)
    done = run(tmp_path, [*copies, WRAPPER.parent, real], token="set")
    assert done.stdout == "real gh: pr view 1 token=set\n"


@pytest.mark.parametrize("old_first", [True, False])
def test_an_older_wrapper_in_another_worktree_is_skipped_too(
    real: Path, tmp_path: Path, old_first: bool
) -> None:  # GHW-01, round 2
    older = tmp_path / "older" / "scripts"
    older.mkdir(parents=True)
    (older / "gh").write_text(OLD)
    (older / "gh").chmod(0o755)
    first = [older, WRAPPER.parent] if old_first else [WRAPPER.parent, older]
    done = run(tmp_path, [*first, real], token="set")
    assert done.stdout == "real gh: pr view 1 token=set\n"
