"""Copy an article workspace into a publish bundle, mechanically.

This replaces the copy/paste steps in PUBLISHING.md:

    python scripts/ci/prepare_bundle.py \
      --workspace "D:/MDzz/AI/boke/articles/<中文名>" \
      --slug stellar-arc

It rewrites bare image filenames to /posts/<slug>/images/..., converts
<!-- game: 作品名 --> markers to game shortcodes, copies only index.md +
配图/*.webp, copies the single workspace mp3 to static/audio/<slug>/bgm.mp3,
and then validates the bundle. It never flips draft/date and never commits.

Use --allow-no-bgm only for an author-approved BGM exemption.
"""

from __future__ import annotations

import argparse
import pathlib
import re
import shutil
import sys
from typing import Any

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from common import (  # noqa: E402
    REPO_ROOT,
    Post,
    Problem,
    configure_stdout,
    load_exceptions,
    load_schema,
    make_post,
    parse_front_matter,
    read_text,
    split_front_matter_text,
)
from validate_content import validate_post  # noqa: E402

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
COVER_LINE = re.compile(
    r"^(\s*(?:cover|banner|banner_pc):\s*)([\"']?)([^\"'\s#]+)\2(\s*(?:#.*)?)$",
    re.M,
)
MD_IMAGE = re.compile(r"(!\[[^\]]*\]\()([^)\s]+)([^)]*\))")
HTML_IMAGE = re.compile(r"(<img\b[^>]*\bsrc=[\"'])([^\"']+)([\"'])", re.I)
GAME_MARKER = re.compile(r"<!--\s*game:\s*(.*?)\s*-->")
FENCE = re.compile(r"```.*?```", re.S)
TEMPLATE_MARKERS = (
    "发布前我会检查并清理这些注释",
    "workspace（唯一编辑处）",
    "配图块：下面是示例",
    "模板说明",
)


def map_outside_fences(text: str, fn) -> str:
    parts = FENCE.split(text)
    for index in range(0, len(parts), 2):
        parts[index] = fn(parts[index])
    return "".join(parts)


def strip_template_instructions(text: str) -> str:
    def comment_repl(match: re.Match[str]) -> str:
        body = match.group(0)
        if any(marker in body for marker in TEMPLATE_MARKERS):
            return ""
        return body

    text = re.sub(r"<!--.*?-->", comment_repl, text, flags=re.S)
    text = re.sub(r"^正文从这里开始。\s*$", "", text, flags=re.M)
    text = re.sub(
        r"\nC 版式（多作品分段）才需要：.*?A/B 版式不需要这段，删掉即可。\s*$",
        "\n",
        text,
        flags=re.S,
    )
    return text


def rewrite_covers(front_raw: str, slug: str, images: set[str]) -> str:
    prefix = f"/posts/{slug}/images/"

    def repl(match: re.Match[str]) -> str:
        head, quote, value, tail = match.groups()
        if value.startswith(("/", "http://", "https://", "//")):
            return match.group(0)
        if value not in images:
            return match.group(0)
        return f"{head}{quote}{prefix}{value}{quote}{tail}"

    return COVER_LINE.sub(repl, front_raw)


def rewrite_body_media(body: str, slug: str, images: set[str]) -> str:
    prefix = f"/posts/{slug}/images/"

    def md_repl(match: re.Match[str]) -> str:
        head, value, tail = match.groups()
        if value.startswith(("/", "http://", "https://", "//")):
            return match.group(0)
        if value not in images:
            return match.group(0)
        return f"{head}{prefix}{value}{tail}"

    def html_repl(match: re.Match[str]) -> str:
        head, value, tail = match.groups()
        if value.startswith(("/", "http://", "https://", "//")):
            return match.group(0)
        if value not in images:
            return match.group(0)
        return f"{head}{prefix}{value}{tail}"

    body = MD_IMAGE.sub(md_repl, body)
    return HTML_IMAGE.sub(html_repl, body)


def rewrite_game_markers(body: str, games: list[dict[str, Any]]) -> str:
    by_id = {str(game.get("id")): game for game in games if isinstance(game, dict)}
    by_title = {
        str(game.get("title")): game
        for game in games
        if isinstance(game, dict) and game.get("title")
    }

    def repl(match: re.Match[str]) -> str:
        name = match.group(1).strip()
        game = by_title.get(name) or by_id.get(name)
        if not game:
            choices = ", ".join(sorted(by_title)) or "(no games)"
            raise Problem(f"cannot map <!-- game: {name} -->; game titles are: {choices}")
        return f'{{{{< game id="{game.get("id")}" >}}}}'

    def process(text: str) -> str:
        return GAME_MARKER.sub(repl, text)

    return map_outside_fences(body, process)


def validate_workspace(front: dict[str, Any], images: set[str], *, allow_no_bgm: bool) -> list[str]:
    errors: list[str] = []
    for key in ("title", "date", "draft", "categories"):
        if key not in front:
            errors.append(f"front matter is missing {key}")
    if front.get("draft") is not False and front.get("draft") is not True:
        errors.append("draft must be true or false")
    games = front.get("games")
    if games is not None and not isinstance(games, list):
        errors.append("games must be a list")
    for index, game in enumerate(games or []):
        if not isinstance(game, dict):
            errors.append(f"games[{index}] must be a mapping")
            continue
        score = game.get("score")
        if score is not None and (not isinstance(score, (int, float)) or isinstance(score, bool)):
            errors.append(f"games[{index}].score must be a number 0-10 (got {score!r})")
        radar = game.get("radar")
        if radar is not None:
            if not isinstance(radar, dict):
                errors.append(f"games[{index}].radar must be a mapping")
            else:
                for key in ("story", "character", "music", "art"):
                    value = radar.get(key)
                    if not isinstance(value, (int, float)) or isinstance(value, bool):
                        errors.append(f"games[{index}].radar.{key} must be a number (got {value!r})")
    bgm = front.get("bgm")
    if bgm is None and not allow_no_bgm:
        errors.append("bgm is missing; add bgm.title/bgm.artist and a workspace mp3, or pass --allow-no-bgm")
    elif isinstance(bgm, dict):
        for key in ("title", "artist"):
            if not isinstance(bgm.get(key), str) or not bgm.get(key, "").strip():
                errors.append(f"bgm.{key} is required")
    elif bgm is not None:
        errors.append("bgm must be a mapping")
    # Covers/banners may be bare in the workspace; verify the referenced file exists.
    for key in ("cover", "banner", "banner_pc"):
        value = front.get(key)
        if isinstance(value, str) and value and not value.startswith(("/", "http://", "https://", "//")):
            if value not in images:
                errors.append(f"{key} references {value!r}, which is not in 配图/")
    for index, game in enumerate(games or []):
        if not isinstance(game, dict):
            continue
        value = game.get("cover")
        if isinstance(value, str) and value and not value.startswith(("/", "http://", "https://", "//")):
            if value not in images:
                errors.append(f"games[{index}].cover references {value!r}, which is not in 配图/")
    return errors


def prepare(workspace: pathlib.Path, slug: str, repo: pathlib.Path, *, allow_no_bgm: bool) -> int:
    if not SLUG_RE.match(slug):
        print(f"FAIL  slug must be lowercase ASCII letters/digits/hyphens (got {slug!r})", file=sys.stderr)
        return 1
    if not workspace.is_dir():
        print(f"FAIL  workspace does not exist: {workspace}", file=sys.stderr)
        return 1
    index = workspace / "index.md"
    images_dir = workspace / "配图"
    if not index.is_file():
        print(f"FAIL  missing {index}", file=sys.stderr)
        return 1
    if not images_dir.is_dir():
        print(f"FAIL  missing {images_dir}", file=sys.stderr)
        return 1
    images = {path.name for path in images_dir.glob("*.webp") if path.is_file()}
    if not images:
        print(f"FAIL  no .webp files in {images_dir}", file=sys.stderr)
        return 1

    raw = read_text(index)
    try:
        front_raw, body = split_front_matter_text(raw)
        front = parse_front_matter(front_raw)
    except Problem as exc:
        print(f"FAIL  {index}: {exc}", file=sys.stderr)
        return 1

    errors = validate_workspace(front, images, allow_no_bgm=allow_no_bgm)
    if errors:
        for error in errors:
            print(f"FAIL  {error}", file=sys.stderr)
        return 1

    games = front.get("games") if isinstance(front.get("games"), list) else []
    try:
        new_front = rewrite_covers(front_raw, slug, images)
        new_body = strip_template_instructions(body)
        new_body = rewrite_body_media(new_body, slug, images)
        new_body = rewrite_game_markers(new_body, games)
    except Problem as exc:
        print(f"FAIL  {exc}", file=sys.stderr)
        return 1

    bundle_dir = repo / "content" / "posts" / slug
    workspace_resolved = workspace.resolve()
    if bundle_dir.resolve() == workspace_resolved or workspace_resolved.is_relative_to(bundle_dir.resolve()):
        print("FAIL  refusing to replace a bundle that contains the workspace", file=sys.stderr)
        return 1
    if bundle_dir.exists():
        shutil.rmtree(bundle_dir)
    (bundle_dir / "images").mkdir(parents=True, exist_ok=True)
    bundle_text = f"---{new_front}---{new_body}"
    (bundle_dir / "index.md").write_text(bundle_text, encoding="utf-8")
    for name in sorted(images):
        shutil.copy2(images_dir / name, bundle_dir / "images" / name)

    bgms = sorted(workspace.glob("*.mp3"))
    if len(bgms) > 1:
        names = ", ".join(path.name for path in bgms)
        print(f"FAIL  workspace has multiple mp3 files ({names}); keep exactly one", file=sys.stderr)
        return 1
    audio_dir = repo / "static" / "audio" / slug
    if len(bgms) == 1:
        audio_dir.mkdir(parents=True, exist_ok=True)
        for wav in audio_dir.glob("*.wav"):
            wav.unlink()
        shutil.copy2(bgms[0], audio_dir / "bgm.mp3")
    elif not allow_no_bgm:
        print("FAIL  workspace has no mp3; add one or pass --allow-no-bgm", file=sys.stderr)
        return 1

    try:
        post = make_post(bundle_dir / "index.md", repo)
    except Problem as exc:
        print(f"FAIL  bundle: {exc}", file=sys.stderr)
        return 1
    result = validate_post(post, schema=load_schema(repo), exceptions=load_exceptions(repo))
    for warning in result.warnings:
        print(f"WARN  {warning}")
    if result.errors:
        for error in result.errors:
            print(f"FAIL  {error}", file=sys.stderr)
        print("FAIL  bundle written but invalid; fix the errors above and rerun", file=sys.stderr)
        return 1

    files = sorted(path.relative_to(repo).as_posix() for path in bundle_dir.rglob("*") if path.is_file())
    print(f"OK    bundle {bundle_dir.relative_to(repo)}")
    for name in files:
        print(f"      {name}")
    if len(bgms) == 1:
        print(f"      {audio_dir.relative_to(repo)}/bgm.mp3")
    else:
        print("      (BGM exempt; no audio copied)")
    return 0


def main(argv: list[str] | None = None) -> int:
    configure_stdout()
    parser = argparse.ArgumentParser(description="Copy a workspace into a publish bundle.")
    parser.add_argument("--workspace", required=True, help="article workspace directory containing index.md and 配图/")
    parser.add_argument("--slug", required=True, help="URL slug, lowercase ASCII")
    parser.add_argument("--allow-no-bgm", action="store_true", help="only for an author-approved BGM exemption")
    args = parser.parse_args(argv)
    return prepare(pathlib.Path(args.workspace).expanduser(), args.slug, REPO_ROOT, allow_no_bgm=args.allow_no_bgm)


if __name__ == "__main__":
    raise SystemExit(main())