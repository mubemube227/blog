from __future__ import annotations

import pathlib
import sys
import unittest

CI_DIR = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CI_DIR))

from build_check import problems  # noqa: E402


class BuildProblemsTest(unittest.TestCase):
    def test_actionable_warning_is_reported_without_crashing(self):
        errors, warnings = problems(
            "WARN  game: score missing in /posts/x/\n"
            "ERROR  template: boom\n"
            "WARN  Dart Sass: DEPRECATED [import]\n"
            "WARN  The []interface {} data from 'covers.yml' overridden by higher precedence []interface {} data already in the data tree\n"
        )
        self.assertEqual(["ERROR  template: boom"], errors)
        self.assertEqual(["game: score missing in /posts/x/"], warnings)

    def test_dart_and_known_theme_warnings_are_ignored(self):
        errors, warnings = problems(
            "WARN  Dart Sass: DEPRECATED [global-builtin]\n"
            "WARN  Hugo Reimu 主题使用了 SCSS 框架\n"
            "WARN  Because that use SCSS framework\n"
        )
        self.assertEqual([], errors)
        self.assertEqual([], warnings)


if __name__ == "__main__":
    unittest.main()