"""Skip the pre-push tests when the same files have already passed them.

    uv run --locked python scripts/tested_tree.py run <command ...>
    uv run --locked python scripts/tested_tree.py skip-if-tested <command ...>

``run`` notes the tree, runs the command, and records the tree as tested if the
command succeeds: ``make test`` and ``make test-all`` run pytest this way.
``skip-if-tested`` exits at once when the tree matches the record, and otherwise does
what ``run`` does: the pre-push hook runs pytest this way, so a push straight after a
passing ``make check`` does not run the tests a second time. CI runs every test
regardless.

"The tree" is the bytes of every file git would see: tracked files as they are on
disk, and untracked files that are not ignored, each with its path and whether it is
executable. The bytes are hashed directly, so neither the index (whose
assume-unchanged or skip-worktree flags could hide an edit) nor git's line-ending and
clean filters stand between the hash and what the tests read. The tree is noted
before the command starts, so a file changed while the tests run makes the record
miss. The record is kept per worktree, in the git directory, and holds the last tree
that passed; a failed run clears it. Nothing is recorded or skipped while
PYTEST_ADDOPTS is set, since it can narrow the tests that run.

In the pre-push hook, pre-commit has set unstaged edits aside before this runs, so
the tree hashed there is the staged files plus untracked ones: what the hook's
pytest would test.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path

RECORD = "bsc-tested-tree"


def _git(*args: str) -> str:
    """Git's one-line answer as a path string: bytes decoded as the OS decodes paths.

    No text mode: it would turn a carriage return into a newline and fail on bytes that
    are not UTF-8, and either can be part of a checkout's path. Only git's own final
    newline is removed.
    """
    done = subprocess.run(["git", *args], check=True, capture_output=True)
    return os.fsdecode(done.stdout.removesuffix(b"\n"))


def _read(record: Path) -> str:
    """The recorded tree, or "" if there is none (a failed run may delete it at any moment)."""
    try:
        return record.read_text().strip()
    except FileNotFoundError:
        return ""


def tree_hash() -> str:
    """A hash of the paths, executable bits and bytes of the files git would see."""
    root = Path(_git("rev-parse", "--show-toplevel"))
    # Raw bytes, split on NUL only: a name may hold any byte but NUL, and stripping
    # or decoding the listing would drop or merge names.
    listing = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        check=True,
        capture_output=True,
    ).stdout
    digest = hashlib.sha256()
    for name in sorted({n for n in listing.split(b"\0") if n}):
        path = root / os.fsdecode(name)
        digest.update(name + b"\0")
        if path.is_symlink():
            digest.update(b"link\0" + os.fsencode(os.readlink(path)))
        elif path.is_file():
            digest.update(b"exec\0" if os.access(path, os.X_OK) else b"file\0")
            digest.update(path.read_bytes())
        else:
            digest.update(b"missing")
        digest.update(b"\0\0")
    return digest.hexdigest()


def record_path() -> Path:
    return Path(_git("rev-parse", "--git-path", RECORD))


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] not in ("run", "skip-if-tested"):
        print(__doc__, file=sys.stderr)
        return 2
    mode, command = argv[0], argv[1:]
    tree = tree_hash()
    record = record_path()
    narrowed = bool(os.environ.get("PYTEST_ADDOPTS", "").strip())
    if mode == "skip-if-tested" and not narrowed and _read(record) == tree:
        print(f"Tests skipped: these files (tree {tree[:12]}) already passed them.")
        return 0
    code = subprocess.run(command).returncode
    if code != 0:
        record.unlink(missing_ok=True)
    elif not narrowed:
        record.write_text(tree + "\n")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
