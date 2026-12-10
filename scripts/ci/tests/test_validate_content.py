from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

CI_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CI_DIR))

from common import load_schema, make_post, read_text  # noqa: E402
from prepare_bundle import prepare  # noqa: E402
from validate_content import validate_post  # noqa: E402


BASE_SCHEMA = load_schema()
EXCEPTIONS = {"bgm_policy_start": "2026-11-27", "bgm_exempt": {"exempt-post": "author approved"}}


def good_front(**overrides):
    front = {
        "title": "Test",
        "date": "2026-12-01",
        "draft": False,
        "categories": ["Galgame"],
        "cover": "/posts/good/images/cover.webp",
        "review_layout": "top",
        "bgm": {"title": "Song", "artist": "Artist"},
        "games": [
            {
                "id": "game-one",
                "title": "Game One",
                "studio": "Studio",
                "release": "2026-01-01",
                "score": 8.5,
                "cover": "/posts/good/images/cover-game-one.webp",
                "radar": {"story": 8, "character": 7, "music": 9, "art": 8},
            }
        ],
    }
    front.update(overrides)
    return front


def make_repo(root: Path, slug: str = "good", body: str = "Body\n", front: dict | None = None) -> Path:
    repo = root / "repo"
    bundle = repo / "content" / "posts" / slug
    (bundle / "images").mkdir(parents=True)
    (bundle / "images" / "cover.webp").write_bytes(b"cover")
    (bundle / "images" / "cover-game-one.webp").write_bytes(b"cover-one")
    (repo / "static" / "audio" / slug).mkdir(parents=True)
    (repo / "static" / "audio" / slug / "bgm.mp3").write_bytes(b"mp3")
    (repo / "schemas").mkdir(parents=True)
    shutil.copy2(
        Path(__file__).resolve().parents[3] / "schemas" / "post.schema.json",
        repo / "schemas" / "post.schema.json",
    )
    (repo / "scripts" / "ci").mkdir(parents=True)
    (repo / "scripts" / "ci" / "exceptions.json").write_text(
        '{"bgm_policy_start": "2026-11-27", "bgm_exempt": {"exempt-post": "author approved"}}',
        encoding="utf-8",
    )
    text = f"---\n{yaml.safe_dump(front or good_front(), allow_unicode=True, sort_keys=False)}---\n{body}"
    (bundle / "index.md").write_text(text, encoding="utf-8")
    return repo


class ValidateTest(unittest.TestCase):
    def run_case(self, front=None, body="Body\n", slug="good"):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        repo = make_repo(Path(temp.name), slug=slug, body=body, front=front)
        post = make_post(repo / "content" / "posts" / slug / "index.md", repo)
        return validate_post(post, schema=BASE_SCHEMA, exceptions=EXCEPTIONS)

    def assert_error(self, result, needle):
        self.assertTrue(any(needle in error for error in result.errors), result.errors)

    def test_good_bundle_passes(self):
        result = self.run_case()
        self.assertEqual([], result.errors, result.errors)

    def test_score_must_be_number(self):
        front = good_front()
        front["games"][0]["score"] = "8.5"
        result = self.run_case(front)
        self.assert_error(result, "score must be a number")

    def test_radar_must_be_complete(self):
        front = good_front()
        front["games"][0]["radar"] = {"story": 8}
        result = self.run_case(front)
        self.assert_error(result, "radar.character is missing")

    def test_shortcode_id_must_exist(self):
        front = good_front(review_layout="sections")
        result = self.run_case(front, body='{{< game id="missing" >}}\n')
        self.assert_error(result, "is not in games[]")

    def test_sections_draft_with_partial_shortcodes_fails(self):
        front = good_front(draft=True, review_layout="sections")
        front["games"].append(
            {
                "id": "game-two",
                "title": "Game Two",
                "studio": "Studio",
                "release": "2026-02-02",
                "score": 7.0,
                "cover": "/posts/good/images/cover-game-one.webp",
                "radar": {"story": 7, "character": 7, "music": 7, "art": 7},
            }
        )
        result = self.run_case(front, body='{{< game id="game-one" >}}\n\nBody\n')
        self.assert_error(result, "game-two' has no")

    def test_sections_draft_without_any_shortcodes_warns_only(self):
        front = good_front(draft=True, review_layout="sections")
        result = self.run_case(front)
        self.assertEqual([], result.errors, result.errors)
        self.assertTrue(any("has no" in warning for warning in result.warnings), result.warnings)

    def test_body_image_must_exist(self):
        result = self.run_case(body="![x](/posts/good/images/nope.webp)\n")
        self.assert_error(result, "missing file")

    def test_published_post_needs_bgm(self):
        front = good_front()
        front.pop("bgm")
        result = self.run_case(front)
        self.assert_error(result, "bgm is required")

    def test_bgm_exemption_skips_bgm(self):
        front = good_front()
        front.pop("bgm")
        result = self.run_case(front, slug="exempt-post")
        self.assertFalse(any("bgm is required" in error for error in result.errors), result.errors)

    def test_draft_still_checks_structural_fields(self):
        front = good_front(draft=True)
        front["games"][0]["score"] = "待定"
        result = self.run_case(front)
        self.assert_error(result, "score must be a number")

    def test_bundle_template_residue_fails(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        repo = make_repo(Path(temp.name))
        index = repo / "content" / "posts" / "good" / "index.md"
        index.write_text(
            index.read_text(encoding="utf-8") + "\n<!-- 模板说明：remove me -->\n",
            encoding="utf-8",
        )
        post = make_post(index, repo)
        result = validate_post(post, schema=BASE_SCHEMA, exceptions=EXCEPTIONS)
        self.assert_error(result, "template instruction left in bundle")

    def test_bundle_extra_file_fails(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        repo = make_repo(Path(temp.name))
        (repo / "content" / "posts" / "good" / "notes.txt").write_text("x", encoding="utf-8")
        post = make_post(repo / "content" / "posts" / "good" / "index.md", repo)
        result = validate_post(post, schema=BASE_SCHEMA, exceptions=EXCEPTIONS)
        self.assert_error(result, "bundle must contain only")

    def test_future_date_fails_for_published(self):
        front = good_front(date="2099-01-01")
        result = self.run_case(front)
        self.assert_error(result, "future date")

    def test_prepare_bundle_rewrites_marker_and_paths(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        repo = root / "repo"
        (repo / "schemas").mkdir(parents=True)
        shutil.copy2(Path(__file__).resolve().parents[3] / "schemas" / "post.schema.json", repo / "schemas" / "post.schema.json")
        (repo / "scripts" / "ci").mkdir(parents=True)
        (repo / "scripts" / "ci" / "exceptions.json").write_text(
            '{"bgm_policy_start": "2026-11-27", "bgm_exempt": {}}', encoding="utf-8"
        )
        workspace = root / "workspace"
        (workspace / "配图").mkdir(parents=True)
        (workspace / "配图" / "cover.webp").write_bytes(b"c")
        (workspace / "配图" / "cover-game-one.webp").write_bytes(b"g")
        (workspace / "bgm.mp3").write_bytes(b"m")
        front = good_front(
            draft=True,
            cover="cover.webp",
            review_layout="sections",
            games=[
                {
                    "id": "game-one",
                    "title": "Game One",
                    "studio": "Studio",
                    "release": "2026-01-01",
                    "score": 8.5,
                    "cover": "cover-game-one.webp",
                    "radar": {"story": 8, "character": 7, "music": 9, "art": 8},
                }
            ],
        )
        body = "<!-- 填写说明：发布前我会检查并清理这些注释 -->\n<!-- 模板说明：C 版式标记 -->\n<!-- game: Game One -->\n![shot](cover.webp)\n"
        (workspace / "index.md").write_text(
            f"---\n{yaml.safe_dump(front, allow_unicode=True, sort_keys=False)}---\n{body}", encoding="utf-8"
        )
        code = prepare(workspace, "stellar-arc", repo, allow_no_bgm=False)
        self.assertEqual(0, code)
        bundle = repo / "content" / "posts" / "stellar-arc"
        text = read_text(bundle / "index.md")
        self.assertIn('{{< game id="game-one" >}}', text)
        self.assertIn("/posts/stellar-arc/images/cover.webp", text)
        self.assertNotIn("填写说明", text)
        self.assertNotIn("模板说明", text)
        self.assertTrue((bundle / "images" / "cover.webp").is_file())
        self.assertTrue((repo / "static" / "audio" / "stellar-arc" / "bgm.mp3").is_file())


if __name__ == "__main__":
    unittest.main()