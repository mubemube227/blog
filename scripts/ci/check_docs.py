"""Validate repo-path references in the remaining agent/human docs.

This is the linter that replaced the 3.8 KB directory table in CLAUDE.md:
the prose only names paths that must exist, and this check proves it.

    python scripts/ci/check_docs.py
"""

from __future__ import annotations

import argparse
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from common import REPO_ROOT, Result, configure_stdout, print_result  # noqa: E402

ROOT_DOCS = ("CLAUDE.md", "README.md", "PUBLISHING.md", "IMAGE-SOURCING.md", "部署清单.md")
PATH_PREFIXES = (
    "layouts/",
    "static/",
    "scripts/",
    "docs/",
    "config/",
    "schemas/",
    "archetypes/",
    "content/",
    "data/",
    "assets/",
    "themes/",
)
SKIP_PREFIXES = ("http", "python", "git", "/posts/", "/audio/", "/images/", "/css/", "/js/", "./", "D:", "C:")
CLAUDE_BUDGET = 4096


def doc_files(repo: pathlib.Path) -> list[pathlib.Path]:
    files = [repo / name for name in ROOT_DOCS if (repo / name).is_file()]
    files.extend(sorted((repo / "docs").glob("*.md")))
    archetype = repo / "archetypes" / "posts" / "index.md"
    if archetype.is_file():
        files.append(archetype)
    return files


def is_repo_path(value: str) -> bool:
    if not value or any(ch in value for ch in "<>*|") or " " in value:
        return False
    if value.startswith(SKIP_PREFIXES):
        return False
    return value.startswith(PATH_PREFIXES) or value in ("hugo.toml", "README.md", "CLAUDE.md")


def run(repo: pathlib.Path = REPO_ROOT) -> Result:
    result = Result()
    claude = repo / "CLAUDE.md"
    if claude.is_file() and claude.stat().st_size > CLAUDE_BUDGET:
        result.warn(
            f"CLAUDE.md is {claude.stat().st_size} bytes (budget {CLAUDE_BUDGET}); "
            "move specialized guidance to docs/ so it is only loaded on demand"
        )
    for path in doc_files(repo):
        text = path.read_text(encoding="utf-8")
        for match in re.finditer(r"`([^`\n]+)`", text):
            value = match.group(1).strip().strip("。，；：")
            if not is_repo_path(value):
                continue
            if not (repo / value).exists():
                result.error(f"{path.relative_to(repo).as_posix()}: path does not exist: {value}")
    return result


def main(argv: list[str] | None = None) -> int:
    configure_stdout()
    parser = argparse.ArgumentParser(description="Validate repo path references in docs.")
    parser.parse_args(argv)
    return print_result(run(), "doc paths")


if __name__ == "__main__":
    raise SystemExit(main())