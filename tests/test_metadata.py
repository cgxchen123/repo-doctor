import re
import unittest
from pathlib import Path

from repo_doctor import __version__

ROOT = Path(__file__).resolve().parent.parent


class VersionConsistencyTests(unittest.TestCase):
    def test_pyproject_version_matches_package(self):
        text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        match = re.search(r'^version = "([^"]+)"', text, re.M)
        self.assertIsNotNone(match)
        self.assertEqual(match.group(1), __version__)

    def test_readme_install_tag_matches_version(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        tags = re.findall(r"archive/refs/tags/v(\d+\.\d+\.\d+)\.tar\.gz", text)
        self.assertTrue(tags)
        self.assertEqual(set(tags), {__version__})

    def test_changelog_lists_current_version(self):
        text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn(f"## [{__version__}]", text)

    def test_roadmap_lists_current_version(self):
        text = (ROOT / "ROADMAP.md").read_text(encoding="utf-8")
        self.assertIn(f"## {__version__}（", text)


if __name__ == "__main__":
    unittest.main()
