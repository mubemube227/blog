"""Convert upscaled PNGs into the workspace's 配图/*.webp files.

    python scripts/ci/convert_webp.py --workspace <ws> \
      --map cover.webp=header.png --map cover-game-one.webp=cover.png \
      --map 01.webp=body.png

Values are paths relative to <workspace>/超分/. The source is kept at its
upscaled size (no crop, no downscale) and encoded as WebP.
"""

from __future__ import annotations

import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from common import configure_stdout  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    configure_stdout()
    parser = argparse.ArgumentParser(description="Convert upscaled PNGs to WebP.")
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--map", action="append", default=[], metavar="DEST=SRC", help="e.g. cover.webp=header.png")
    parser.add_argument("--quality", type=int, default=85)
    args = parser.parse_args(argv)

    try:
        from PIL import Image
    except ImportError:
        print("FAIL  Pillow is missing; use C:/Users/shiki/miniconda3/python.exe", file=sys.stderr)
        return 1

    workspace = pathlib.Path(args.workspace).expanduser().resolve()
    source_dir = workspace / "超分"
    target_dir = workspace / "配图"
    target_dir.mkdir(parents=True, exist_ok=True)
    if not source_dir.is_dir():
        print(f"FAIL  missing {source_dir}", file=sys.stderr)
        return 1
    if not args.map:
        print("FAIL  pass at least one --map DEST=SRC", file=sys.stderr)
        return 1

    failures = 0
    for item in args.map:
        if "=" not in item:
            print(f"FAIL  bad --map {item!r}; expected DEST=SRC", file=sys.stderr)
            failures += 1
            continue
        dest_name, src_name = item.split("=", 1)
        source = source_dir / src_name.strip()
        target = target_dir / dest_name.strip()
        if not source.is_file():
            print(f"FAIL  source missing: {source}", file=sys.stderr)
            failures += 1
            continue
        try:
            with Image.open(source) as image:
                size = image.size
                image.convert("RGB").save(target, "WEBP", quality=args.quality, method=6)
        except Exception as exc:
            print(f"FAIL  {source}: {exc}", file=sys.stderr)
            failures += 1
            continue
        print(f"OK    {source.name} -> {target.name} ({size[0]}x{size[1]})")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())