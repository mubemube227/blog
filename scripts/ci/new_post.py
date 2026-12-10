"""Create a workspace for a new article and move Hugo's archetype there.

    python scripts/ci/new_post.py --slug stellar-arc --name "星轨回廊"

The workspace is outside the git repo, at <repo>/../articles/<name>/. Hugo's
generated `images/.gitkeep` is removed because the workspace uses 配图/.
"""

from __future__ import annotations

import argparse
import os
import pathlib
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


def main(argv: list[str] | None = None) -> int:
    configure_stdout()
    parser = argparse.ArgumentParser(description="Create an external article workspace.")
    parser.add_argument("--slug", required=True, help="URL slug, lowercase ASCII")
    parser.add_argument("--name", required=True, help="workspace folder name (usually the Chinese title)")
    parser.add_argument("--articles-root", default=str(REPO_ROOT.parent / "articles"))
    args = parser.parse_args(argv)

    repo = REPO_ROOT
    hugo = find_hugo(repo)
    if not hugo:
        print("FAIL  no Hugo binary; put it in .tmp-hugo/ or set HUGO_BIN", file=sys.stderr)
        return 1
    generated = repo / "content" / "posts" / args.slug
    if generated.exists():
        print(f"FAIL  Hugo bundle already exists: {generated}", file=sys.stderr)
        return 1
    target = pathlib.Path(args.articles_root).expanduser() / args.name
    if target.exists():
        print(f"FAIL  workspace already exists: {target}", file=sys.stderr)
        return 1

    proc = subprocess.run(
        [hugo, "new", "content", f"posts/{args.slug}"],
        cwd=repo,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
    )
    if proc.returncode != 0:
        print((proc.stdout or "") + (proc.stderr or ""), file=sys.stderr)
        return proc.returncode
    if not generated.is_dir():
        print(f"FAIL  Hugo did not create {generated}", file=sys.stderr)
        return 1

    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(generated), str(target))
    for name in ("配图", "候选", "超分", "原图", "预览"):
        (target / name).mkdir(exist_ok=True)
    images = target / "images"
    if images.is_dir():
        shutil.rmtree(images)
    print(f"OK    workspace {target}")
    print(f"      next: edit {target / 'index.md'}, put WebP files in {target / '配图'}")
    print("      then: python scripts/ci/prepare_bundle.py --workspace <workspace> --slug <slug>")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())