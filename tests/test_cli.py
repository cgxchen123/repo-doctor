import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from repo_doctor.cli import main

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


class CliTests(unittest.TestCase):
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
        write(self.root, ".github/workflows/ci.yml", "name: ci\n")

    def run_cli(self, argv):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = main(argv)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_healthy_repo_exit_zero(self):
        self.make_healthy()
        code, out, _ = self.run_cli([str(self.root)])
        self.assertEqual(code, 0)
        self.assertIn("0 error(s)", out)
        self.assertIn("no findings", out)

    def test_error_repo_exit_one(self):
        code, out, _ = self.run_cli([str(self.root)])
        self.assertEqual(code, 1)
        self.assertIn("missing README file", out)

    def test_exit_zero_flag_overrides(self):
        code, _, _ = self.run_cli([str(self.root), "--exit-zero"])
        self.assertEqual(code, 0)

    def test_json_output_shape(self):
        self.make_healthy()
        write(self.root, "README.md", GOOD_README + "\n[bad](missing.md)\n")
        code, out, _ = self.run_cli([str(self.root), "--json"])
        self.assertEqual(code, 1)
        payload = json.loads(out)
        self.assertEqual(payload["root"], str(self.root.resolve()))
        self.assertEqual(payload["summary"]["error"], 1)
        self.assertEqual(payload["summary"]["total"], len(payload["findings"]))
        self.assertEqual(payload["findings"][0]["check"], "local-links")

    def test_missing_directory_returns_2(self):
        code, _, err = self.run_cli([str(self.root / "nope")])
        self.assertEqual(code, 2)
        self.assertIn("not a directory", err)

    def test_non_positive_max_file_mb_returns_2(self):
        self.make_healthy()
        code, _, err = self.run_cli([str(self.root), "--max-file-mb", "0"])
        self.assertEqual(code, 2)
        self.assertIn("--max-file-mb", err)

    def test_markdown_format_lists_findings(self):
        self.make_healthy()
        write(self.root, "README.md", GOOD_README + "\n[bad](missing.md)\n")
        code, out, _ = self.run_cli([str(self.root), "--format", "markdown"])
        self.assertEqual(code, 1)
        self.assertIn("## repo-doctor report", out)
        self.assertIn("| Severity | Check | Location | Message |", out)
        self.assertIn("| error | local-links |", out)
        self.assertIn("broken local link: missing.md", out)

    def test_markdown_format_no_findings(self):
        self.make_healthy()
        code, out, _ = self.run_cli([str(self.root), "--format", "markdown"])
        self.assertEqual(code, 0)
        self.assertIn("No findings - repository looks healthy.", out)

    def test_markdown_format_escapes_pipe(self):
        self.make_healthy()
        write(self.root, "README.md", GOOD_README + "\n[bad](a|b.md)\n")
        code, out, _ = self.run_cli([str(self.root), "--format", "markdown"])
        self.assertEqual(code, 1)
        self.assertIn("a\\|b.md", out)

    def test_format_json_equals_json_flag(self):
        self.make_healthy()
        code, out, _ = self.run_cli([str(self.root), "--format", "json"])
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["summary"]["total"], 0)

    def test_list_checks_lists_all_names(self):
        code, out, _ = self.run_cli(["--list-checks"])
        self.assertEqual(code, 0)
        for name in ("required-files", "readme-sections", "local-links", "secrets", "large-files"):
            self.assertIn(name, out)

    def test_cli_ignore_pattern(self):
        self.make_healthy()
        write(self.root, "docs/generated/page.md", "[bad](missing.md)\n")
        code, out, _ = self.run_cli([str(self.root), "--ignore", "docs/generated/**"])
        self.assertEqual(code, 0)
        self.assertNotIn("broken local link", out)

    def test_cli_ignore_repeatable(self):
        self.make_healthy()
        write(self.root, "a/page.md", "[bad](missing.md)\n")
        write(self.root, "b/notes.md", "[bad](missing.md)\n")
        code, out, _ = self.run_cli([str(self.root), "--ignore", "a/**", "--ignore", "b/**"])
        self.assertEqual(code, 0)
        self.assertNotIn("broken local link", out)

    def test_cli_ignore_merges_with_config(self):
        self.make_healthy()
        write(self.root, "a/page.md", "[bad](missing.md)\n")
        write(self.root, "b/notes.md", "[bad](missing.md)\n")
        write(self.root, ".repo-doctor.json", '{"ignore": ["a/**"]}')
        code, out, _ = self.run_cli([str(self.root), "--ignore", "b/**"])
        self.assertEqual(code, 0)
        self.assertNotIn("broken local link", out)

    def test_version_exits_zero(self):
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            with self.assertRaises(SystemExit) as ctx:
                main(["--version"])
        self.assertEqual(ctx.exception.code, 0)
        self.assertIn("repo-doctor", stdout.getvalue())


if __name__ == "__main__":
    unittest.main()
