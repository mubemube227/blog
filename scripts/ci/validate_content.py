"""Validate post front matter and publish bundles.

This replaces the prose checklists in PUBLISHING.md. Run it from anywhere:

    python scripts/ci/validate_content.py

Exit code 0 = every tracked post is structurally valid. Published posts dated
on/after the BGM policy start also need a real mp3 and BGM metadata; the
single author-approved exception lives in scripts/ci/exceptions.json.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys
from typing import Any

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from common import (  # noqa: E402
    REPO_ROOT,
    Post,
    Problem,
    Result,
    configure_stdout,
    game_shortcode_ids,
    image_refs,
    is_external,
    iter_posts,
    leftover_game_markers,
    load_exceptions,
    load_schema,
    make_post,
    normalize_ref,
    print_result,
    resolve_static,
    to_jsonable,
)

RADAR_KEYS = ("story", "character", "music", "art")
TEMPLATE_RESIDUE = (
    "发布前我会检查并清理这些注释",
    "workspace（唯一编辑处）",
    "配图块：下面是示例",
    "模板说明",
    "正文从这里开始写",
)


def _parse_date(value: Any) -> dt.date | None:
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            return dt.date.fromisoformat(text[:10])
        except ValueError:
            return None
    return None


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _check_media(
    post: Post,
    ref: Any,
    label: str,
    result: Result,
    *,
    published: bool,
    allow_legacy_static: bool,
    allow_bare: bool,
) -> None:
    if ref is None or ref == "":
        return
    if not isinstance(ref, str):
        result.error(f"{post.rel}: {label} must be a string")
        return
    raw = ref.strip()
    norm = normalize_ref(raw)
    if not norm:
        return
    if is_external(norm):
        if published:
            result.error(f"{post.rel}: {label} uses an external URL ({raw}); localize it under static/ or images/")
        else:
            result.warn(f"{post.rel}: {label} uses an external URL ({raw})")
        return
    if norm.startswith("/posts/"):
        expected = f"/posts/{post.slug}/images/"
        if not norm.startswith(expected):
            result.error(f"{post.rel}: {label} must start with {expected} (got {raw})")
            return
        rel = norm[len(expected) :]
        path = post.repo / "content" / "posts" / post.slug / "images" / rel
        if not path.is_file():
            result.error(f"{post.rel}: {label} points to a missing file: {path.relative_to(post.repo)}")
        return
    if norm.startswith("/images/"):
        if published and post.bundle and not allow_legacy_static:
            result.error(f"{post.rel}: {label} must use /posts/{post.slug}/images/... for bundle posts (got {raw})")
            return
        path = resolve_static(post.repo, norm)
        if not path.is_file():
            result.error(f"{post.rel}: {label} points to a missing static file: {raw}")
        return
    if norm.startswith("/"):
        path = resolve_static(post.repo, norm)
        if not path.is_file():
            result.error(f"{post.rel}: {label} points to a missing static file: {raw}")
        return
    # A bare filename. This is legal in the external workspace, but not in a
    # publish bundle; prepare_bundle.py rewrites it.
    if published:
        result.error(f"{post.rel}: {label} must be /posts/{post.slug}/images/... (got bare {raw})")
    elif post.bundle and not allow_bare:
        result.warn(f"{post.rel}: {label} is still a bare filename ({raw}); prepare_bundle.py will rewrite it")


def _check_bundle_files(post: Post, result: Result) -> None:
    if not post.bundle:
        return
    bundle_dir = post.repo / "content" / "posts" / post.slug
    if not bundle_dir.is_dir():
        return
    for path in sorted(bundle_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(bundle_dir).as_posix()
        if rel == "index.md":
            continue
        if rel.startswith("images/") and rel.lower().endswith(".webp"):
            continue
        result.error(
            f"{post.rel}: bundle must contain only index.md + images/*.webp; found {rel}"
        )


def _check_games(post: Post, result: Result, *, published: bool) -> list[str]:
    front = post.front
    games = front.get("games")
    if games is None:
        if front.get("review_layout") == "sections":
            result.error(f"{post.rel}: review_layout is sections but games is missing")
        return []
    if not isinstance(games, list) or not games:
        result.error(f"{post.rel}: games must be a non-empty list")
        return []
    layout = front.get("review_layout")
    if layout not in ("top", "sections"):
        result.error(f"{post.rel}: review_layout must be top or sections when games is present (got {layout!r})")

    ids: list[str] = []
    for index, game in enumerate(games):
        prefix = f"games[{index}]"
        if not isinstance(game, dict):
            result.error(f"{post.rel}: {prefix} must be a mapping")
            continue
        game_id = game.get("id")
        if not isinstance(game_id, str) or not game_id.strip():
            result.error(f"{post.rel}: {prefix}.id is required")
        else:
            if game_id in ids:
                result.error(f"{post.rel}: duplicate games id {game_id!r}")
            ids.append(game_id)
        if not isinstance(game.get("title"), str) or not game.get("title", "").strip():
            result.error(f"{post.rel}: {prefix}.title is required")

        if published:
            for key in ("studio", "release", "score", "cover"):
                if game.get(key) in (None, ""):
                    result.error(f"{post.rel}: {prefix}.{key} is required for a published post")

        score = game.get("score")
        if score is not None:
            if not _is_number(score):
                result.error(f"{post.rel}: {prefix}.score must be a number 0-10 (got {score!r})")
            elif not (0 <= float(score) <= 10):
                result.error(f"{post.rel}: {prefix}.score must be between 0 and 10 (got {score})")

        radar = game.get("radar")
        if radar is not None:
            if not isinstance(radar, dict):
                result.error(f"{post.rel}: {prefix}.radar must be a mapping")
            else:
                for key in RADAR_KEYS:
                    if key not in radar:
                        result.error(f"{post.rel}: {prefix}.radar.{key} is missing")
                        continue
                    value = radar.get(key)
                    if not _is_number(value):
                        result.error(f"{post.rel}: {prefix}.radar.{key} must be a number 0-10 (got {value!r})")
                    elif not (0 <= float(value) <= 10):
                        result.error(f"{post.rel}: {prefix}.radar.{key} must be between 0 and 10 (got {value})")
                for key in radar:
                    if key not in RADAR_KEYS:
                        result.error(f"{post.rel}: {prefix}.radar has unknown key {key!r}")

        tags = game.get("tags")
        if tags is not None and not isinstance(tags, list):
            result.error(f"{post.rel}: {prefix}.tags must be a list")

        cover = game.get("cover")
        _check_media(
            post,
            cover,
            f"{prefix}.cover",
            result,
            published=published,
            allow_legacy_static=not post.bundle,
            allow_bare=not published,
        )

    shortcodes = game_shortcode_ids(post.body)
    for game_id, line in shortcodes:
        if game_id not in ids:
            result.error(f"{post.rel}:{line}: game shortcode id {game_id!r} is not in games[]")

    if layout == "sections":
        for name, line in leftover_game_markers(post.body):
            result.error(
                f"{post.rel}:{line}: unconverted <!-- game: {name} --> marker; "
                "replace it with {{< game id=\"...\" >}}"
            )
        present = {game_id for game_id, _ in shortcodes}
        for game_id in ids:
            if game_id not in present:
                message = f"{post.rel}: games id {game_id!r} has no {{< game >}} block in the body"
                # A draft with no shortcodes at all may still be unfinished (warn).
                # A partial set means an existing section block was lost (error):
                # the archetype says every game gets a {{< game >}} line in C layout.
                if published or shortcodes:
                    result.error(message)
                else:
                    result.warn(message)
    elif shortcodes:
        result.error(f"{post.rel}: review_layout is {layout!r} but the body contains game shortcodes")

    return ids


def validate_post(
    post: Post,
    *,
    schema: dict[str, Any] | None = None,
    exceptions: dict[str, Any] | None = None,
) -> Result:
    result = Result()
    if post.raw.startswith("__PARSE_ERROR__"):
        result.error(f"{post.rel}: {post.raw[len('__PARSE_ERROR__'):]}")
        return result
    try:
        front = post.front
    except Problem as exc:
        result.error(f"{post.rel}: {exc}")
        return result

    schema = schema if schema is not None else load_schema(post.repo)
    exceptions = exceptions if exceptions is not None else load_exceptions(post.repo)

    try:
        import jsonschema

        validator = jsonschema.Draft202012Validator(schema)
        errors = sorted(validator.iter_errors(to_jsonable(front)), key=lambda e: list(e.path))
        for error in errors:
            where = ".".join(str(part) for part in error.path) or "<front matter>"
            result.error(f"{post.rel}: {where}: {error.message}")
    except ImportError:
        result.warn(f"{post.rel}: jsonschema is not installed; structural checks skipped")

    title = front.get("title")
    if not isinstance(title, str) or not title.strip():
        result.error(f"{post.rel}: title is required")

    post_date = _parse_date(front.get("date"))
    if post_date is None:
        result.error(f"{post.rel}: date must be a YYYY-MM-DD date")
    elif post.published and post_date > dt.date.today():
        result.error(f"{post.rel}: published post has a future date ({post_date}); Hugo will not build it")

    categories = front.get("categories")
    if not isinstance(categories, list) or not categories:
        result.error(f"{post.rel}: categories must be a non-empty list")

    if post.published and front.get("cover") in (None, ""):
        result.error(f"{post.rel}: cover is required for a published post")

    _check_media(
        post,
        front.get("cover"),
        "cover",
        result,
        published=post.published,
        allow_legacy_static=not post.bundle,
        allow_bare=not post.published,
    )
    _check_media(
        post,
        front.get("banner"),
        "banner",
        result,
        published=post.published,
        allow_legacy_static=not post.bundle,
        allow_bare=not post.published,
    )
    _check_media(
        post,
        front.get("banner_pc"),
        "banner_pc",
        result,
        published=post.published,
        allow_legacy_static=not post.bundle,
        allow_bare=not post.published,
    )

    for ref, line in image_refs(post.body):
        norm = normalize_ref(ref)
        if not norm:
            continue
        if is_external(norm):
            if post.published:
                result.error(f"{post.rel}:{line}: external image URL is not allowed ({ref}); localize it")
            else:
                result.warn(f"{post.rel}:{line}: external image URL ({ref})")
            continue
        if norm.startswith("/") or "/" not in norm:
            _check_media(
                post,
                ref,
                f"body image at line {line}",
                result,
                published=post.published,
                allow_legacy_static=not post.bundle,
                allow_bare=not post.published,
            )

    _check_games(post, result, published=post.published)
    _check_bundle_files(post, result)
    if post.bundle:
        for marker in TEMPLATE_RESIDUE:
            if marker in post.raw:
                result.error(f"{post.rel}: template instruction left in bundle ({marker!r}); run prepare_bundle.py")

    bgm_policy_start = _parse_date(exceptions.get("bgm_policy_start")) or dt.date(2026, 11, 27)
    bgm_exempt = exceptions.get("bgm_exempt", {}) if isinstance(exceptions, dict) else {}
    if post.published and post_date is not None and post_date >= bgm_policy_start and post.slug not in bgm_exempt:
        bgm = front.get("bgm")
        if not isinstance(bgm, dict):
            result.error(f"{post.rel}: bgm is required for posts dated on/after {bgm_policy_start}")
        else:
            for key in ("title", "artist"):
                value = bgm.get(key)
                if not isinstance(value, str) or not value.strip():
                    result.error(f"{post.rel}: bgm.{key} is required for a published post")
        audio = post.repo / "static" / "audio" / post.slug / "bgm.mp3"
        if not audio.is_file():
            result.error(f"{post.rel}: missing static/audio/{post.slug}/bgm.mp3")
        audio_dir = post.repo / "static" / "audio" / post.slug
        if audio_dir.is_dir():
            wavs = sorted(audio_dir.glob("*.wav"))
            if wavs:
                names = ", ".join(p.name for p in wavs)
                result.error(f"{post.rel}: do not use .wav placeholders ({names}); use bgm.mp3")

    return result


def run(repo: pathlib.Path = REPO_ROOT) -> tuple[int, list[Result]]:
    schema = load_schema(repo)
    exceptions = load_exceptions(repo)
    results: list[Result] = []
    posts = list(iter_posts(repo))
    for post in posts:
        result = validate_post(post, schema=schema, exceptions=exceptions)
        results.append(result)
        if result.errors:
            for error in result.errors:
                print(f"FAIL  {error}")
            for warning in result.warnings:
                print(f"WARN  {warning}")
    errors = sum(len(r.errors) for r in results)
    warnings = sum(len(r.warnings) for r in results)
    published = sum(1 for p in posts if p.published)
    drafts = len(posts) - published
    if errors:
        print(f"FAIL  content: {errors} error(s), {warnings} warning(s) across {len(posts)} posts")
        return 1, results
    print(f"OK    content: {published} published, {drafts} draft(s), {warnings} warning(s)")
    return 0, results


def main(argv: list[str] | None = None) -> int:
    configure_stdout()
    parser = argparse.ArgumentParser(description="Validate Hugo post front matter and bundles.")
    parser.add_argument("--json", action="store_true", help="print a machine-readable summary")
    args = parser.parse_args(argv)
    code, results = run()
    if args.json:
        payload = {
            "ok": code == 0,
            "errors": [e for r in results for e in r.errors],
            "warnings": [w for r in results for w in r.warnings],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())