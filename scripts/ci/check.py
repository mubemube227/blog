"""Run all repo checks. This is the single command for CI and pre-commit.

    python scripts/ci/check.py
    python scripts/ci/check.py --build --drafts
"""

from __future__ import annotations

import argparse
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from common import REPO_ROOT, configure_stdout  # noqa: E402


def run_tests(repo: pathlib.Path) -> int:
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "scripts/ci/tests", "-v"],
        cwd=repo,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return proc.returncode


def main(argv: list[str] | None = None) -> int:
    configure_stdout()
    parser = argparse.ArgumentParser(description="Run tests, content checks, repo checks, optionally a build.")
    parser.add_argument("--build", action="store_true", help="also run scripts/ci/build_check.py")
    parser.add_argument("--drafts", action="store_true", help="include drafts in the build check")
    parser.add_argument("--skip-tests", action="store_true", help="skip the unit tests")
    args = parser.parse_args(argv)

    failures = 0
    if not args.skip_tests:
        code = run_tests(REPO_ROOT)
        print(("OK    tests" if code == 0 else "FAIL  tests"))
        failures += code != 0

    from validate_content import run as run_content

    code, _ = run_content(REPO_ROOT)
    failures += code != 0

    from check_repo import run as run_repo

    repo_result = run_repo(REPO_ROOT)
    for warning in repo_result.warnings:
        print(f"WARN  {warning}")
    for error in repo_result.errors:
        print(f"FAIL  {error}")
    print("OK    repo invariants" if repo_result.ok else f"FAIL  repo invariants: {len(repo_result.errors)} error(s)")
    failures += not repo_result.ok

    from check_docs import run as run_docs

    docs_result = run_docs(REPO_ROOT)
    for warning in docs_result.warnings:
        print(f"WARN  {warning}")
    for error in docs_result.errors:
        print(f"FAIL  {error}")
    print("OK    doc paths" if docs_result.ok else f"FAIL  doc paths: {len(docs_result.errors)} error(s)")
    failures += not docs_result.ok

    if args.build:
        from build_check import main as build_main

        build_argv = ["--drafts"] if args.drafts else []
        code = build_main(build_argv)
        failures += code != 0

    if failures:
        print(f"FAIL  check: {failures} stage(s) failed")
        return 1
    print("OK    check: all stages passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())