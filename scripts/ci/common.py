"""Shared helpers for the repo checks.

All paths are resolved from the repository root (blog/), so the scripts work
from any current directory and from CI.
"""

from __future__ import annotations

import datetime as _dt
import json
import pathlib
import re
import subprocess
import sys
from dataclasses import dataclass, field
from typing import Any, Iterable

import yaml

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
POSTS_DIR = REPO_ROOT / "content" / "posts"
STATIC_DIR = REPO_ROOT / "static"
SCHEMA_PATH = REPO_ROOT / "schemas" / "post.schema.json"
EXCEPTIONS_PATH = REPO_ROOT / "scripts" / "ci" / "exceptions.json"

IMAGE_MD = re.compile(r"!\[[^\]]*\]\(([^)\s]+)(?:\s+[\"'][^\"']*[\"'])?\)")
IMAGE_HTML = re.compile(r"<img\b[^>]*\bsrc=[\"']([^\"']+)[\"']", re.I)
GAME_SHORTCODE = re.compile(r"\{\{<\s*game\s+id\s*=\s*\"([^\"]+)\"\s*>\}\}")
GAME_MARKER = re.compile(r"<!--\s*game:\s*(.*?)\s*-->")
FENCE = re.compile(r"```.*?```", re.S)
HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)


class Problem(Exception):
    """A content or configuration problem that should fail the check."""


@dataclass
class Post:
    path: pathlib.Path
    slug: str
    bundle: bool
    front: dict[str, Any]
    body: str
    repo: pathlib.Path = REPO_ROOT
    raw: str = ""
    front_raw: str = ""

    @property
    def rel(self) -> str:
        return str(self.path.relative_to(self.repo)).replace("\\", "/")

    @property
    def published(self) -> bool:
        return not bool(self.front.get("draft", False))


@dataclass
class Result:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)

    @property
    def ok(self) -> bool:
        return not self.errors

    def merge(self, other: "Result", prefix: str = "") -> None:
        self.errors.extend(prefix + e for e in other.errors)
        self.warnings.extend(prefix + w for w in other.warnings)


def read_text(path: pathlib.Path) -> str:
    return path.read_text(encoding="utf-8")


def split_front_matter_text(text: str) -> tuple[str, str]:
    if text.startswith("﻿"):
        text = text[1:]
    if not text.startswith("---"):
        raise Problem("missing YAML front matter (expected a leading --- line)")
    parts = text.split("---", 2)
    if len(parts) != 3:
        raise Problem("unterminated YAML front matter")
    return parts[1], parts[2]


def parse_front_matter(front_raw: str) -> dict[str, Any]:
    try:
        data = yaml.safe_load(front_raw)
    except yaml.YAMLError as exc:
        raise Problem(f"invalid YAML front matter: {exc}") from exc
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise Problem("front matter must be a YAML mapping")
    return data


def to_jsonable(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): to_jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_jsonable(v) for v in value]
    if isinstance(value, (_dt.datetime, _dt.date)):
        return value.isoformat()
    return value


def load_exceptions(repo: pathlib.Path = REPO_ROOT) -> dict[str, Any]:
    path = repo / "scripts" / "ci" / "exceptions.json"
    if not path.exists():
        return {}
    try:
        data = json.loads(read_text(path))
    except json.JSONDecodeError as exc:
        raise Problem(f"invalid exceptions JSON: {exc}") from exc
    return data if isinstance(data, dict) else {}


def load_schema(repo: pathlib.Path = REPO_ROOT) -> dict[str, Any]:
    path = repo / "schemas" / "post.schema.json"
    if not path.exists():
        raise Problem("schemas/post.schema.json is missing")
    return json.loads(read_text(path))


def make_post(path: pathlib.Path, repo: pathlib.Path = REPO_ROOT) -> Post:
    raw = read_text(path)
    front_raw, body = split_front_matter_text(raw)
    front = parse_front_matter(front_raw)
    if path.name == "index.md":
        slug = path.parent.name
        bundle = True
    else:
        slug = path.stem
        bundle = False
    return Post(path, slug, bundle, front, body, repo, raw, front_raw)


def iter_posts(repo: pathlib.Path = REPO_ROOT) -> Iterable[Post]:
    posts_dir = repo / "content" / "posts"
    if not posts_dir.exists():
        return
    for path in sorted(posts_dir.rglob("*.md")):
        if path.name == "_index.md":
            continue
        try:
            yield make_post(path, repo)
        except Problem as exc:
            # Yield a placeholder so the caller can report it with the path.
            yield Post(
                path,
                path.parent.name if path.name == "index.md" else path.stem,
                path.name == "index.md",
                {},
                "",
                repo,
                f"__PARSE_ERROR__{exc}",
            )


def strip_code_fences(body: str) -> str:
    return FENCE.sub("", body)


def strip_html_comments(body: str) -> str:
    return HTML_COMMENT.sub("", body)


def image_refs(body: str) -> list[tuple[str, int]]:
    clean = strip_html_comments(strip_code_fences(body))
    refs: list[tuple[str, int]] = []
    for pattern in (IMAGE_MD, IMAGE_HTML):
        for match in pattern.finditer(clean):
            line = clean[: match.start()].count("\n") + 1
            refs.append((match.group(1).strip(), line))
    return refs


def game_shortcode_ids(body: str) -> list[tuple[str, int]]:
    clean = strip_code_fences(body)
    ids: list[tuple[str, int]] = []
    for match in GAME_SHORTCODE.finditer(clean):
        line = clean[: match.start()].count("\n") + 1
        src_line = clean.splitlines()[line - 1].lstrip()
        if src_line.startswith("#"):
            continue
        ids.append((match.group(1), line))
    return ids


def leftover_game_markers(body: str) -> list[tuple[str, int]]:
    clean = strip_code_fences(body)
    out: list[tuple[str, int]] = []
    for match in GAME_MARKER.finditer(clean):
        line = clean[: match.start()].count("\n") + 1
        out.append((match.group(1).strip(), line))
    return out


def normalize_ref(ref: str) -> str:
    ref = ref.strip().strip("<>").replace("\\", "/")
    ref = ref.split("#", 1)[0].split("?", 1)[0]
    return ref


def is_external(ref: str) -> bool:
    low = ref.lower()
    return low.startswith(("http://", "https://", "//", "data:", "mailto:"))


def resolve_static(repo: pathlib.Path, ref: str) -> pathlib.Path:
    return repo / "static" / normalize_ref(ref).lstrip("/")


def git(repo: pathlib.Path, *args: str, check: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=repo,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=check,
    )


def print_result(result: Result, title: str) -> int:
    for warning in result.warnings:
        print(f"WARN  {warning}")
    for error in result.errors:
        print(f"FAIL  {error}")
    if result.ok:
        print(f"OK    {title}")
        return 0
    print(f"FAIL  {title}: {len(result.errors)} error(s), {len(result.warnings)} warning(s)")
    return 1


def configure_stdout() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:
        pass