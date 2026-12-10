"""Check repo-level invariants that used to live as prose in CLAUDE.md.

Run:

    python scripts/ci/check_repo.py

This deliberately checks code/config state, not documentation wording.
"""

from __future__ import annotations

import argparse
import pathlib
import sys
import tomllib
from typing import Any

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from common import (  # noqa: E402
    REPO_ROOT,
    Result,
    configure_stdout,
    git,
    load_exceptions,
    make_post,
    print_result,
    read_text,
)

PARAMS = "config/_default/params.yml"
HUGO = "hugo.toml"
THEME_LOCK = "scripts/ci/theme.lock"

REQUIRED_PATHS = [
    "archetypes/posts/index.md",
    "assets/js/search.js",
    "data/covers.yml",
    "data/friends.yml",
    "layouts/404.html",
    "layouts/index.json",
    "layouts/partials/header.html",
    "layouts/partials/article.html",
    "layouts/partials/post.html",
    "layouts/partials/post/bgm.html",
    "layouts/partials/post/game-review.html",
    "layouts/partials/post/game-radar.html",
    "layouts/partials/post/game-review-list.html",
    "layouts/search.html",
    "layouts/shortcodes/game.html",
    "layouts/shortcodes/game-gallery.html",
    "schemas/post.schema.json",
    "scripts/ci/check.py",
    "scripts/ci/check_docs.py",
    "scripts/ci/build_check.py",
    "scripts/ci/validate_content.py",
    "scripts/ci/prepare_bundle.py",
    "scripts/ci/new_post.py",
    "scripts/ci/convert_webp.py",
    "static/css/custom.css",
    "static/css/gs-v6.css",
    "static/css/gs-v7.css",
    "static/fonts/gsdj-serif-display.woff2",
    "static/images/home/hero-blur.webp",
    "static/images/home/hero-wide-blur.webp",
    "static/images/home/hero-wide.webp",
    "static/images/home/hero.webp",
    "static/js/bgm-player.js",
    "static/js/theme-switch.js",
    "static/resources/twikoo@2.0.17/dist/twikoo.all.min.js",
    "themes/reimu/layouts/partials/header.html",
]

FORBIDDEN_HOSTS = [
    "fonts.googleapis.com",
    "fonts.gstatic.com",
    "cdn.jsdelivr.net",
    "unpkg.com",
    "cdnjs.cloudflare.com",
    "google-analytics.com",
    "googletagmanager.com",
]

SCAN_DIRS = ["layouts", "static/css", "static/js", "assets/css", "assets/js"]
SCAN_SUFFIXES = {".html", ".css", ".js", ".yml", ".yaml", ".json", ".toml"}

FORBIDDEN_TRACKED = ("public/", "resources/_gen/", "scripts-tmp/", ".tmp-", ".claude/")


def dig(data: Any, *keys: str, default: Any = None) -> Any:
    current = data
    for key in keys:
        if not isinstance(current, dict) or key not in current:
            return default
        current = current[key]
    return current


def load_yaml(path: pathlib.Path) -> dict[str, Any]:
    import yaml

    data = yaml.safe_load(read_text(path))
    return data if isinstance(data, dict) else {}


def check_theme_lock(repo: pathlib.Path, result: Result, update: bool) -> None:
    lock_path = repo / THEME_LOCK
    status = git(repo, "status", "--porcelain", "--", "themes/reimu")
    if status.returncode != 0:
        result.warn(f"git unavailable; cannot verify themes/reimu is untouched ({status.stderr.strip()})")
    elif status.stdout.strip():
        result.error("themes/reimu has uncommitted changes; customize via layouts/, static/css/, config/, data/")
    if not str(repo).endswith("blog") and not (repo / ".git").exists():
        return
    tree = git(repo, "rev-parse", "HEAD:themes/reimu")
    if tree.returncode != 0:
        result.warn(f"cannot read HEAD:themes/reimu: {tree.stderr.strip()}")
        return
    current = tree.stdout.strip()
    if update:
        lock_path.write_text(f"reimu {current}\n", encoding="utf-8")
        result.warn(f"updated {THEME_LOCK} to {current}")
        return
    if not lock_path.exists():
        result.error(f"{THEME_LOCK} is missing; run check_repo.py --update-theme-lock once")
        return
    expected = read_text(lock_path).split()
    if len(expected) < 2:
        result.error(f"{THEME_LOCK} is malformed")
        return
    if expected[1] != current:
        result.error(
            "themes/reimu changed since it was vendored; do not edit the theme. "
            f"Expected {expected[1]}, found {current}. If this is a deliberate theme update, "
            "run check_repo.py --update-theme-lock and commit the lock."
        )


def check_tracked_paths(repo: pathlib.Path, result: Result) -> None:
    tracked = git(repo, "ls-files")
    if tracked.returncode != 0:
        result.warn("git unavailable; cannot check ignored paths")
        return
    for line in tracked.stdout.splitlines():
        path = line.strip()
        if any(path.startswith(prefix) or prefix in path for prefix in FORBIDDEN_TRACKED):
            result.error(f"ignored/local path is tracked in git: {path}")


def check_hugo_config(repo: pathlib.Path, result: Result) -> dict[str, Any]:
    path = repo / HUGO
    if not path.exists():
        result.error("hugo.toml is missing")
        return {}
    data = tomllib.loads(read_text(path))
    if data.get("baseURL") != "https://revue-starlight.cv/":
        result.error(f"hugo.toml baseURL must stay https://revue-starlight.cv/ (got {data.get('baseURL')!r})")
    if data.get("theme") != "reimu":
        result.error(f"hugo.toml theme must be reimu (got {data.get('theme')!r})")
    taxonomies = data.get("taxonomies")
    if taxonomies != {"category": "categories"}:
        result.error(f"taxonomies must be only category (got {taxonomies!r}); tag pages are intentionally off")
    outputs = dig(data, "outputs", "home", default=[])
    if "JSON" not in outputs:
        result.error("outputs.home must include JSON; it is the local search index")
    return data


def check_params(repo: pathlib.Path, result: Result) -> dict[str, Any]:
    path = repo / PARAMS
    if not path.exists():
        result.error(f"{PARAMS} is missing")
        return {}
    data = load_yaml(path)

    menu = data.get("menu")
    names = [item.get("name") for item in menu] if isinstance(menu, list) else []
    if names != ["home", "search", "about"]:
        result.error(f"menu must be exactly home/search/about (got {names!r})")
    if data.get("mainSections") != ["posts"]:
        result.error(f"mainSections must be ['posts'] (got {data.get('mainSections')!r})")
    if dig(data, "font", "enable") is not False:
        result.error("font.enable must be false (no Google Fonts; China readers)")
    if dig(data, "dark_mode", "type") is not True:
        result.error("dark_mode.type must be true (site defaults to dark)")
    if data.get("google_analytics") is not False:
        result.error("google_analytics must be false")
    for key in ("aplayer", "meting"):
        if dig(data, "player", key, "enable") is not False:
            result.error(f"player.{key}.enable must be false (no autoplay audio)")
    for key in ("live2d", "live2d_widgets"):
        if dig(data, key, "enable") is not False:
            result.error(f"{key}.enable must be false")
    if dig(data, "algolia_search", "enable") is True:
        result.error("algolia_search.enable must be false; search is local Fuse.js")

    head_end = dig(data, "injector", "head_end", default="")
    if not isinstance(head_end, str):
        result.error("injector.head_end must be a string")
    else:
        order = [head_end.find("/css/custom.css"), head_end.find("/css/gs-v6.css"), head_end.find("/css/gs-v7.css")]
        if any(index < 0 for index in order) or order != sorted(order):
            result.error("injector.head_end must load custom.css, gs-v6.css, gs-v7.css in that order")

    for key in ("banner", "avatar", "cover"):
        ref = data.get(key)
        if not isinstance(ref, str) or not ref:
            continue
        candidates = [
            repo / "static" / ref,
            repo / "assets" / ref,
            repo / "static" / "images" / ref,
            repo / "static" / key / ref,
            repo / "assets" / key / ref,
        ]
        if not any(p.is_file() for p in candidates):
            result.error(f"params.{key} points to a missing file: {ref}")

    return data


def check_post_index(repo: pathlib.Path, result: Result) -> None:
    path = repo / "content" / "posts" / "_index.md"
    if not path.exists():
        result.error("content/posts/_index.md is missing")
        return
    try:
        post = make_post(path, repo)
    except Exception as exc:
        result.error(f"content/posts/_index.md: {exc}")
        return
    build = post.front.get("build")
    if not isinstance(build, dict) or build.get("render") != "never":
        result.error("content/posts/_index.md must keep build.render: never (the /posts/ list page is off)")


def check_required_paths(repo: pathlib.Path, result: Result) -> None:
    for rel in REQUIRED_PATHS:
        if not (repo / rel).exists():
            result.error(f"required path is missing: {rel}")


def check_forbidden_hosts(repo: pathlib.Path, result: Result) -> None:
    for directory in SCAN_DIRS:
        root = repo / directory
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in SCAN_SUFFIXES:
                continue
            text = read_text(path)
            for host in FORBIDDEN_HOSTS:
                if host in text:
                    result.error(f"{path.relative_to(repo).as_posix()} references forbidden host {host}")
    # params.yml may contain commented examples or config for disabled features
    # (e.g. Waline emoji URLs). Only Google-hosted fonts/analytics are hard
    # failures here; disabled vendor fallbacks are not loaded.
    params = repo / PARAMS
    if params.exists():
        for line_no, line in enumerate(read_text(params).splitlines(), 1):
            if line.lstrip().startswith("#"):
                continue
            for host in ("fonts.googleapis.com", "fonts.gstatic.com", "google-analytics.com", "googletagmanager.com"):
                if host in line:
                    result.error(f"{PARAMS}:{line_no}: active config references forbidden host {host}")


def check_audio_template(repo: pathlib.Path, result: Result) -> None:
    path = repo / "layouts" / "partials" / "post" / "bgm.html"
    if not path.exists():
        return
    text = read_text(path)
    if "preload=\"none\"" not in text:
        result.error("layouts/partials/post/bgm.html must keep preload=\"none\" (BGM never autoplays)")
    if "autoplay" in text.lower():
        result.error("layouts/partials/post/bgm.html must not autoplay audio")


def check_frontend_contracts(repo: pathlib.Path, result: Result) -> None:
    post = repo / "layouts" / "partials" / "post.html"
    if post.exists():
        text = read_text(post)
        for class_name in ("post-wrapper", "post-wrap", "post-info"):
            if class_name not in text:
                result.error(f"layouts/partials/post.html must keep the {class_name} class (V6/V7 depend on it)")
    for name in ("gs-v6.css", "gs-v7.css"):
        path = repo / "static" / "css" / name
        if path.exists() and "body:has(#header .ts-menu)" not in read_text(path):
            result.error(f"static/css/{name} must scope home-only rules with body:has(#header .ts-menu)")


def run(repo: pathlib.Path = REPO_ROOT, *, update_theme_lock: bool = False) -> Result:
    result = Result()
    load_exceptions(repo)  # fail early on malformed exceptions JSON
    check_theme_lock(repo, result, update_theme_lock)
    check_tracked_paths(repo, result)
    check_hugo_config(repo, result)
    check_params(repo, result)
    check_post_index(repo, result)
    check_required_paths(repo, result)
    check_forbidden_hosts(repo, result)
    check_audio_template(repo, result)
    check_frontend_contracts(repo, result)
    return result


def main(argv: list[str] | None = None) -> int:
    configure_stdout()
    parser = argparse.ArgumentParser(description="Check repo-level invariants.")
    parser.add_argument(
        "--update-theme-lock",
        action="store_true",
        help="record the current themes/reimu tree hash (only for a deliberate theme update)",
    )
    args = parser.parse_args(argv)
    result = run(update_theme_lock=args.update_theme_lock)
    return print_result(result, "repo invariants")


if __name__ == "__main__":
    raise SystemExit(main())