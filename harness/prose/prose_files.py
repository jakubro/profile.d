"""List the files the prose check reads, relative to the repository root.

A shell file is a tracked `*.sh` or `*.bash` file, or one opening with a shebang naming a shell.
JavaScript and TypeScript files are the tracked ones outside `JS_SKIPPED`.
Files under a `harness/` folder holding no `__init__.py` are not listed.
Each listing keeps only the files under `paths`, or all of them where `paths` is empty.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
JS_SUFFIXES = {".js", ".mjs", ".cjs", ".jsx", ".ts", ".mts", ".cts", ".tsx"}
JS_SKIPPED = {"dist", "coverage", "node_modules"}


def python_files(paths: list[str]) -> list[str]:
    """Return repo-relative paths of every `.py` file the repository holds or is about to hold."""

    return [entry for entry in _repository_files(paths) if entry.endswith(".py")]


def shell_files(paths: list[str]) -> list[str]:
    """Return repo-relative paths of every shell file the repository holds or is about to hold."""

    return [entry for entry in _repository_files(paths) if _is_shell(REPO_ROOT / entry)]


def js_files(paths: list[str]) -> list[str]:
    """Return repo-relative paths of every JavaScript or TypeScript source the repository holds."""

    return [
        entry
        for entry in _repository_files(paths)
        if Path(entry).suffix in JS_SUFFIXES and not JS_SKIPPED & set(Path(entry).parts)
    ]


def _repository_files(paths: list[str]) -> list[str]:
    return [
        entry
        for entry in _all_files()
        if not paths or any(entry == path or entry.startswith(f"{path}/") for path in paths)
    ]


def _all_files() -> list[str]:
    # `git ls-files` searches upward, so its listing counts only when this is the git root.
    toplevel = _git("rev-parse", "--show-toplevel")

    if toplevel is not None and Path(toplevel.strip()).resolve() == REPO_ROOT:
        listed = _git("ls-files", "-z", "--cached", "--others", "--exclude-standard")

        if listed is not None:
            return sorted(
                entry
                for entry in set(listed.split("\0"))
                if entry and not _in_harness_folder(entry) and (REPO_ROOT / entry).is_file()
            )

    return sorted(
        path.relative_to(REPO_ROOT).as_posix()
        for path in REPO_ROOT.rglob("*")
        if path.is_file()
        and not any(
            part in {"__pycache__", "node_modules", ".git"} or part.startswith(".venv")
            for part in path.parts
        )
        and not _in_harness_folder(path.relative_to(REPO_ROOT).as_posix())
    )


def _in_harness_folder(entry: str) -> bool:
    parts = Path(entry).parts

    return any(
        part == "harness" and not REPO_ROOT.joinpath(*parts[: index + 1], "__init__.py").is_file()
        for index, part in enumerate(parts[:-1])
    )


def _is_shell(path: Path) -> bool:
    if path.suffix in {".sh", ".bash"}:
        return True

    with path.open("rb") as handle:
        first = handle.readline(200)

    return re.match(rb"#!.*(^|[/ ])(ba|da|k)?sh(\s|$)", first) is not None


def _git(*args: str) -> str | None:
    try:
        completed = subprocess.run(
            ["git", *args],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return None

    return completed.stdout if completed.returncode == 0 else None
