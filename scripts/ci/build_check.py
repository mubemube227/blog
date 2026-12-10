"""Run the Hugo build and fail on real errors/warnings.

The only accepted warnings are Dart Sass deprecation notices emitted by the
vendored theme. Everything else (missing fields, bad shortcode ids, future
dates, etc.) fails.

    python scripts/ci/build_check.py --drafts
    python scripts/ci/build_check.py --drafts --expect posts/stellar-arc
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from common import REPO_ROOT, configure_stdout  # noqa: E402


def find_hugo(repo: pathlib.Path) -> str | None:
    override = os.environ.get("HUGO_BIN")
    if override:
        return override
    for candidate in (repo / ".tmp-hugo" / "hugo.exe", repo / ".tmp-hugo" / "hugo"):
        if candidate.is_file():
            return str(candidate)
    return shutil.which("hugo")


def build_env(repo: pathlib.Path) -> dict[str, str]:
    env = os.environ.copy()
    sass_dir = repo / ".tmp-sass" / "dart-sass"
    if sass_dir.is_dir():
        env["PATH"] = str(sass_dir) + os.pathsep + env.get("PATH", "")
    return env


def is_ignorable(line: str) -> bool:
    text = line.strip()
    if not text:
        return True
    if "Dart Sass:" in text or "deprecation warnings omitted" in text:
        return True
    # Standard (non-extended) Hugo with external Dart Sass triggers this theme
    # message; the build itself is fine. The data override notices are the
    # site's data/ files replacing the theme defaults, also expected.
    if "主题使用了 SCSS 框架" in text:
        return True
    if "Because that use SCSS framework" in text:
        return True
    if "overridden by higher precedence" in text:
        return True
    if text.startswith(("More info", "Use ", "╷", "│", "╵", "   ")):
        return True
    return False


def problems(output: str) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    for line in output.splitlines():
        if is_ignorable(line):
            continue
        stripped = line.strip()
        if stripped.startswith("ERROR"):
            errors.append(stripped)
        elif stripped.startswith("WARN"):
            warnings.append(re.sub(r"^WARN\s+", "", stripped))
    return errors, warnings


def existing_page(repo: pathlib.Path, public: pathlib.Path, expected: str) -> bool:
    rel = expected.strip("/")
    candidates = [
        public / rel / "index.html",
        public / f"{rel}.html",
        public / rel,
    ]
    return any(path.is_file() for path in candidates)


def main(argv: list[str] | None = None) -> int:
    configure_stdout()
    parser = argparse.ArgumentParser(description="Build the Hugo site and enforce a clean log.")
    parser.add_argument("--drafts", action="store_true", help="include draft posts")
    parser.add_argument("--future", action="store_true", help="include future-dated posts")
    parser.add_argument("--no-clean", action="store_true", help="do not pass --cleanDestinationDir")
    parser.add_argument("--expect", action="append", default=[], help="page path that must exist after the build")
    parser.add_argument("--json", action="store_true", help="print a machine-readable summary")
    args = parser.parse_args(argv)

    repo = REPO_ROOT
    hugo = find_hugo(repo)
    if not hugo:
        print("FAIL  build: no Hugo binary; put it in .tmp-hugo/ or set HUGO_BIN", file=sys.stderr)
        return 1
    sass = shutil.which("sass", path=build_env(repo).get("PATH"))
    if not sass:
        print("WARN  build: no Dart Sass on PATH; Hugo SCSS compilation may fail", file=sys.stderr)

    command = [hugo, "--gc", "--minify"]
    if not args.no_clean:
        command.append("--cleanDestinationDir")
    if args.drafts:
        command.append("--buildDrafts")
    if args.future:
        command.append("--buildFuture")

    proc = subprocess.run(
        command,
        cwd=repo,
        env=build_env(repo),
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        timeout=600,
    )
    output = (proc.stdout or "") + (proc.stderr or "")
    errors, warnings = problems(output)

    public = repo / "public"
    missing = [path for path in args.expect if not existing_page(repo, public, path)]
    if proc.returncode != 0:
        errors.append(f"hugo exited with code {proc.returncode}")
    if not (public / "index.html").is_file():
        errors.append("public/index.html was not produced")

    summary = {
        "ok": not errors and not warnings and not missing,
        "exit": proc.returncode,
        "command": command,
        "errors": errors,
        "warnings": warnings,
        "missing": missing,
    }
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        for warning in warnings:
            print(f"WARN  {warning}")
        for error in errors:
            print(f"FAIL  {error}")
        for path in missing:
            print(f"FAIL  expected page was not built: {path}")
        if summary["ok"]:
            tail = [line for line in output.splitlines() if line.strip().startswith(("Pages", "Total in"))]
            print("OK    build" + (f" ({'; '.join(tail)})" if tail else ""))
        else:
            print(f"FAIL  build: {len(errors)} error(s), {len(warnings)} actionable warning(s)")
            print("--- build log tail ---")
            print("\n".join(output.splitlines()[-30:]))

    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())