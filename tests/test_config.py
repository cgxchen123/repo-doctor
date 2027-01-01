import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from repo_doctor.cli import main

try:
    import tomllib
except ModuleNotFoundError:
    tomllib = None

GOOD_README = (
    "# demo\n\n"
    "## 快速开始\n\n安装说明\n\n"
    "## 用法\n\n用法说明\n\n"
    "## 贡献\n\n贡献说明\n\n"
    "## 许可证\n\nMIT\n"
)


def write(root: Path, rel: str, content: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def make_healthy(self):
        write(self.root, "README.md", GOOD_README)
        write(self.root, "LICENSE", "MIT License\n")
        write(self.root, ".gitignore", "__pycache__/\n")
        write(self.root, "CONTRIBUTING.md", "contributing\n")
        write(self.root, "SECURITY.md", "security\n")
        write(self.root, ".github/workflows/ci.yml", "name: ci\npermissions:\n  contents: read\n")
        write(self.root, ".github/ISSUE_TEMPLATE/config.yml", "blank_issues_enabled: false\n")
        write(self.root, ".github/dependabot.yml", "version: 2\n")

    def write_config(self, data, name=".repo-doctor.json"):
        path = self.root / name
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def run_cli(self, argv):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = main(argv)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_auto_discovers_config_ignore(self):
        self.make_healthy()
        write(self.root, "docs/generated/page.md", "[bad](missing.md)\n")
        self.assertEqual(self.run_cli([str(self.root)])[0], 1)
        self.write_config({"ignore": ["docs/generated/**"]})
        code, out, _ = self.run_cli([str(self.root)])
        self.assertEqual(code, 0)
        self.assertNotIn("broken local link", out)

    def test_ignore_directory_name(self):
        self.make_healthy()
        write(self.root, "vendor/lib/notes.md", "[bad](missing.md)\n")
        self.write_config({"ignore": ["vendor"]})
        code, out, _ = self.run_cli([str(self.root)])
        self.assertEqual(code, 0)
        self.assertNotIn("broken local link", out)

    def test_disable_check(self):
        self.make_healthy()
        write(self.root, "README.md", GOOD_README + "\n[bad](missing.md)\n")
        self.write_config({"disable": ["local-links"]})
        code, out, _ = self.run_cli([str(self.root)])
        self.assertEqual(code, 0)
        self.assertNotIn("broken local link", out)

    def test_max_file_mb_from_config(self):
        self.make_healthy()
        (self.root / "big.bin").write_bytes(b"x" * 2048)
        self.write_config({"max_file_mb": 0.001})
        code, out, _ = self.run_cli([str(self.root)])
        self.assertEqual(code, 0)
        self.assertIn("large-files", out)
        self.assertIn("2048 bytes", out)

    def test_cli_max_file_mb_overrides_config(self):
        self.make_healthy()
        (self.root / "big.bin").write_bytes(b"x" * 2048)
        self.write_config({"max_file_mb": 100})
        code, out, _ = self.run_cli([str(self.root), "--max-file-mb", "0.001"])
        self.assertEqual(code, 0)
        self.assertIn("large-files", out)

    def test_explicit_config_path(self):
        self.make_healthy()
        write(self.root, "README.md", GOOD_README + "\n[bad](missing.md)\n")
        other = self.write_config({"disable": ["local-links"]}, name="custom-config.json")
        code, out, _ = self.run_cli([str(self.root), "--config", str(other)])
        self.assertEqual(code, 0)
        self.assertNotIn("broken local link", out)

    def test_missing_explicit_config_returns_2(self):
        self.make_healthy()
        code, _, err = self.run_cli([str(self.root), "--config", str(self.root / "nope.json")])
        self.assertEqual(code, 2)
        self.assertIn("config file not found", err)

    def test_invalid_json_returns_2(self):
        self.make_healthy()
        (self.root / ".repo-doctor.json").write_text("{not json", encoding="utf-8")
        code, _, err = self.run_cli([str(self.root)])
        self.assertEqual(code, 2)
        self.assertIn("invalid JSON", err)

    def test_unknown_key_returns_2(self):
        self.make_healthy()
        self.write_config({"ignore_paths": []})
        code, _, err = self.run_cli([str(self.root)])
        self.assertEqual(code, 2)
        self.assertIn("unknown key", err)

    def test_unknown_check_name_returns_2(self):
        self.make_healthy()
        self.write_config({"disable": ["nope"]})
        code, _, err = self.run_cli([str(self.root)])
        self.assertEqual(code, 2)
        self.assertIn("unknown check name", err)

    def test_bad_ignore_type_returns_2(self):
        self.make_healthy()
        self.write_config({"ignore": "docs"})
        code, _, err = self.run_cli([str(self.root)])
        self.assertEqual(code, 2)
        self.assertIn("ignore must be a list of strings", err)

    def test_non_positive_config_max_file_mb_returns_2(self):
        self.make_healthy()
        self.write_config({"max_file_mb": 0})
        code, _, err = self.run_cli([str(self.root)])
        self.assertEqual(code, 2)
        self.assertIn("max_file_mb must be a positive number", err)

    def test_disable_required_files(self):
        self.write_config({"disable": ["required-files"]})
        code, out, _ = self.run_cli([str(self.root)])
        self.assertEqual(code, 0)
        self.assertNotIn("missing README", out)

    def make_warning_repo(self):
        write(self.root, "README.md", GOOD_README)
        write(self.root, "LICENSE", "MIT License\n")
        write(self.root, "CONTRIBUTING.md", "contributing\n")
        write(self.root, ".github/workflows/ci.yml", "name: ci\npermissions:\n  contents: read\n")

    def test_fail_on_from_config(self):
        self.make_warning_repo()
        code, out, _ = self.run_cli([str(self.root)])
        self.assertEqual(code, 0)
        self.assertIn("1 warning(s)", out)
        self.write_config({"fail_on": "warning"})
        code, _, _ = self.run_cli([str(self.root)])
        self.assertEqual(code, 1)

    def test_cli_fail_on_overrides_config(self):
        self.make_warning_repo()
        self.write_config({"fail_on": "warning"})
        code, _, _ = self.run_cli([str(self.root), "--fail-on", "error"])
        self.assertEqual(code, 0)

    def test_invalid_fail_on_returns_2(self):
        self.make_healthy()
        self.write_config({"fail_on": "fatal"})
        code, _, err = self.run_cli([str(self.root)])
        self.assertEqual(code, 2)
        self.assertIn("fail_on", err)

    def test_non_string_fail_on_returns_2(self):
        self.make_healthy()
        self.write_config({"fail_on": 1})
        code, _, err = self.run_cli([str(self.root)])
        self.assertEqual(code, 2)
        self.assertIn("fail_on", err)

    def test_fail_on_multiple_paths_per_repo_config(self):
        self.make_healthy()
        with tempfile.TemporaryDirectory() as other_dir:
            other = Path(other_dir)
            write(other, "README.md", GOOD_README)
            write(other, "LICENSE", "MIT License\n")
            write(other, "CONTRIBUTING.md", "contributing\n")
            write(other, ".github/workflows/ci.yml", "name: ci\npermissions:\n  contents: read\n")
            (other / ".repo-doctor.json").write_text(json.dumps({"fail_on": "warning"}), encoding="utf-8")
            code, _, _ = self.run_cli([str(self.root), str(other)])
            self.assertEqual(code, 1)


    def test_baseline_from_config(self):
        self.make_healthy()
        write(self.root, "README.md", GOOD_README + "\n[bad](missing.md)\n")
        baseline = self.root / "baseline.json"
        baseline.write_text(
            json.dumps(
                {
                    "version": 1,
                    "findings": [
                        {"check": "local-links", "path": "README.md", "message": "broken local link: missing.md"}
                    ],
                }
            ),
            encoding="utf-8",
        )
        self.write_config({"baseline": "baseline.json"})
        code, out, _ = self.run_cli([str(self.root)])
        self.assertEqual(code, 0)
        self.assertIn("no findings", out)

    def test_invalid_baseline_type_returns_2(self):
        self.make_healthy()
        self.write_config({"baseline": 5})
        code, _, err = self.run_cli([str(self.root)])
        self.assertEqual(code, 2)
        self.assertIn("baseline must be a non-empty string", err)

    def test_missing_config_baseline_file_returns_2(self):
        self.make_healthy()
        self.write_config({"baseline": "nope.json"})
        code, _, err = self.run_cli([str(self.root)])
        self.assertEqual(code, 2)
        self.assertIn("cannot read baseline", err)


@unittest.skipIf(tomllib is None, "pyproject.toml config requires Python 3.11+")
class PyprojectConfigTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def make_healthy(self):
        write(self.root, "README.md", GOOD_README)
        write(self.root, "LICENSE", "MIT License\n")
        write(self.root, ".gitignore", "__pycache__/\n")
        write(self.root, "CONTRIBUTING.md", "contributing\n")
        write(self.root, "SECURITY.md", "security\n")
        write(self.root, ".github/workflows/ci.yml", "name: ci\npermissions:\n  contents: read\n")
        write(self.root, ".github/ISSUE_TEMPLATE/config.yml", "blank_issues_enabled: false\n")
        write(self.root, ".github/dependabot.yml", "version: 2\n")

    def write_pyproject(self, text):
        path = self.root / "pyproject.toml"
        path.write_text(text, encoding="utf-8")
        return path

    def run_cli(self, argv):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = main(argv)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_pyproject_ignore_applied(self):
        self.make_healthy()
        write(self.root, "docs/generated/page.md", "[bad](missing.md)\n")
        self.assertEqual(self.run_cli([str(self.root)])[0], 1)
        self.write_pyproject('[tool.repo-doctor]\nignore = ["docs/generated/**"]\n')
        code, out, _ = self.run_cli([str(self.root)])
        self.assertEqual(code, 0)
        self.assertIn("no findings", out)

    def test_pyproject_fail_on_and_max_file_mb(self):
        self.make_healthy()
        write(self.root, "big.bin", "x" * 2048)
        self.write_pyproject('[tool.repo-doctor]\nmax_file_mb = 0.001\nfail_on = "warning"\n')
        code, out, _ = self.run_cli([str(self.root)])
        self.assertEqual(code, 1)
        self.assertIn("large-files", out)

    def test_pyproject_without_table_is_ignored(self):
        self.make_healthy()
        self.write_pyproject('[project]\nname = "demo"\nversion = "1.0.0"\n')
        code, out, _ = self.run_cli([str(self.root)])
        self.assertEqual(code, 0)
        self.assertIn("no findings", out)

    def test_json_config_takes_precedence_over_pyproject(self):
        self.make_healthy()
        (self.root / ".gitignore").unlink()
        self.write_pyproject('[tool.repo-doctor]\nfail_on = "warning"\n')
        self.assertEqual(self.run_cli([str(self.root)])[0], 1)
        (self.root / ".repo-doctor.json").write_text(json.dumps({"fail_on": "error"}), encoding="utf-8")
        code, out, _ = self.run_cli([str(self.root)])
        self.assertEqual(code, 0)

    def test_explicit_config_beats_pyproject(self):
        self.make_healthy()
        (self.root / ".gitignore").unlink()
        self.write_pyproject('[tool.repo-doctor]\nfail_on = "warning"\n')
        explicit = self.root / "other.json"
        explicit.write_text(json.dumps({"fail_on": "error"}), encoding="utf-8")
        code, out, _ = self.run_cli(["--config", str(explicit), str(self.root)])
        self.assertEqual(code, 0)

    def test_pyproject_unknown_key_returns_2(self):
        self.make_healthy()
        self.write_pyproject("[tool.repo-doctor]\nunknown = 1\n")
        code, _, err = self.run_cli([str(self.root)])
        self.assertEqual(code, 2)
        self.assertIn("unknown key", err)

    def test_pyproject_unknown_check_name_returns_2(self):
        self.make_healthy()
        self.write_pyproject('[tool.repo-doctor]\ndisable = ["nope"]\n')
        code, _, err = self.run_cli([str(self.root)])
        self.assertEqual(code, 2)
        self.assertIn("unknown check name", err)

    def test_invalid_toml_returns_2(self):
        self.make_healthy()
        self.write_pyproject("[tool.repo-doctor\nignore = []\n")
        code, _, err = self.run_cli([str(self.root)])
        self.assertEqual(code, 2)
        self.assertIn("invalid TOML", err)


if __name__ == "__main__":
    unittest.main()
