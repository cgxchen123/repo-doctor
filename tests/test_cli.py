import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

from repo_doctor.checks import CHECK_DESCRIPTIONS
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

    def make_healthy_in(self, root):
        write(root, "README.md", GOOD_README)
        write(root, "LICENSE", "MIT License\n")
        write(root, ".gitignore", "__pycache__/\n")
        write(root, "CONTRIBUTING.md", "contributing\n")
        write(root, "SECURITY.md", "security\n")
        write(root, ".github/workflows/ci.yml", "name: ci\npermissions:\n  contents: read\n")
        write(root, ".github/ISSUE_TEMPLATE/config.yml", "blank_issues_enabled: false\n")
        write(root, ".github/dependabot.yml", "version: 2\n")

    def make_healthy(self):
        self.make_healthy_in(self.root)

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
        for name in ("required-files", "readme-sections", "readme-title", "readme-image-alt", "docs-index", "local-links", "markdown-fences", "markdown-tables", "markdown-headings", "secrets", "merge-conflicts", "stale-counts", "workflow-action-refs", "workflow-job-timeout", "workflow-paths", "workflow-deprecated-commands", "workflow-pull-request-target", "package-fields", "package-scripts", "license-mismatch", "large-files"):
            self.assertIn(name, out)

    def test_list_checks_json_outputs_names_and_descriptions(self):
        code, out, _ = self.run_cli(["--list-checks", "--json"])
        self.assertEqual(code, 0)
        checks = json.loads(out)["checks"]
        self.assertEqual(len(checks), len(CHECK_DESCRIPTIONS))
        self.assertIn({"name": "readme-title", "description": CHECK_DESCRIPTIONS["readme-title"]}, checks)
        self.assertIn({"name": "readme-image-alt", "description": CHECK_DESCRIPTIONS["readme-image-alt"]}, checks)
        self.assertIn({"name": "markdown-fences", "description": CHECK_DESCRIPTIONS["markdown-fences"]}, checks)
        self.assertIn({"name": "markdown-tables", "description": CHECK_DESCRIPTIONS["markdown-tables"]}, checks)
        self.assertIn({"name": "markdown-headings", "description": CHECK_DESCRIPTIONS["markdown-headings"]}, checks)
        self.assertIn({"name": "workflow-action-refs", "description": CHECK_DESCRIPTIONS["workflow-action-refs"]}, checks)
        self.assertIn({"name": "workflow-job-timeout", "description": CHECK_DESCRIPTIONS["workflow-job-timeout"]}, checks)
        self.assertIn({"name": "workflow-paths", "description": CHECK_DESCRIPTIONS["workflow-paths"]}, checks)
        self.assertIn({"name": "workflow-deprecated-commands", "description": CHECK_DESCRIPTIONS["workflow-deprecated-commands"]}, checks)
        self.assertIn({"name": "workflow-pull-request-target", "description": CHECK_DESCRIPTIONS["workflow-pull-request-target"]}, checks)
        self.assertIn({"name": "docs-index", "description": CHECK_DESCRIPTIONS["docs-index"]}, checks)
        self.assertIn({"name": "package-fields", "description": CHECK_DESCRIPTIONS["package-fields"]}, checks)
        self.assertIn({"name": "package-scripts", "description": CHECK_DESCRIPTIONS["package-scripts"]}, checks)
        self.assertIn({"name": "license-mismatch", "description": CHECK_DESCRIPTIONS["license-mismatch"]}, checks)
        self.assertEqual(set(checks[0]), {"name", "description"})

    def test_list_checks_format_json_matches_json_flag(self):
        _, text_out, _ = self.run_cli(["--list-checks"])
        _, flag_out, _ = self.run_cli(["--list-checks", "--json"])
        code, format_out, _ = self.run_cli(["--list-checks", "--format", "json"])
        self.assertEqual(code, 0)
        self.assertEqual(format_out, flag_out)
        self.assertNotEqual(format_out, text_out)

    def test_stale_count_reported_as_error(self):
        self.make_healthy()
        write(self.root, "docs/a.md", "# a\n")
        write(self.root, "README.md", GOOD_README + '\ntotal: 5 <!-- repo-doctor:count 5 "docs/*.md" -->\n')
        code, out, _ = self.run_cli([str(self.root)])
        self.assertEqual(code, 1)
        self.assertIn("stale-counts README.md:", out)
        self.assertIn("expected 5, matched 1", out)

    def test_stale_count_matching_exits_zero(self):
        self.make_healthy()
        write(self.root, "docs/a.md", "# a\n")
        write(self.root, "README.md", GOOD_README + '\ntotal: 1 <!-- repo-doctor:count 1 "docs/*.md" -->\n')
        code, out, _ = self.run_cli([str(self.root)])
        self.assertEqual(code, 0)

    def test_merge_conflict_reported_as_error(self):
        self.make_healthy()
        write(self.root, "app.py", "<<<<<<< HEAD\nours\n=======\ntheirs\n>>>>>>> feature\n")
        code, out, _ = self.run_cli([str(self.root)])
        self.assertEqual(code, 1)
        self.assertIn("[error] merge-conflicts app.py:1: unresolved merge conflict marker: <<<<<<<", out)

    def test_disable_merge_conflicts(self):
        self.make_healthy()
        write(self.root, "app.py", "<<<<<<< HEAD\n")
        code, out, _ = self.run_cli([str(self.root), "--disable", "merge-conflicts"])
        self.assertEqual(code, 0)
        self.assertNotIn("merge-conflicts", out)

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

    def test_multiple_paths_report_each_repo(self):
        self.make_healthy()
        with tempfile.TemporaryDirectory() as other_dir:
            other = Path(other_dir)
            write(other, "README.md", "# broken\n\n[bad](missing.md)\n")
            code, out, _ = self.run_cli([str(self.root), str(other)])
            self.assertEqual(code, 1)
            self.assertIn(str(self.root.resolve()), out)
            self.assertIn(str(other.resolve()), out)
            self.assertIn("broken local link: missing.md", out)

    def test_multiple_paths_all_healthy_exit_zero(self):
        self.make_healthy()
        with tempfile.TemporaryDirectory() as other_dir:
            other = Path(other_dir)
            self.make_healthy_in(other)
            code, out, _ = self.run_cli([str(self.root), str(other)])
            self.assertEqual(code, 0)
            self.assertIn(str(other.resolve()), out)

    def test_multiple_paths_json_reports_array(self):
        self.make_healthy()
        with tempfile.TemporaryDirectory() as other_dir:
            other = Path(other_dir)
            self.make_healthy_in(other)
            code, out, _ = self.run_cli([str(self.root), str(other), "--json"])
            self.assertEqual(code, 0)
            payload = json.loads(out)
            self.assertEqual(len(payload["reports"]), 2)
            self.assertEqual({item["root"] for item in payload["reports"]}, {str(self.root.resolve()), str(other.resolve())})

    def test_multiple_paths_with_config_returns_2(self):
        self.make_healthy()
        cfg = write(self.root, "custom-config.json", "{}")
        with tempfile.TemporaryDirectory() as other_dir:
            code, _, err = self.run_cli([str(self.root), other_dir, "--config", str(cfg)])
            self.assertEqual(code, 2)
            self.assertIn("single path", err)

    def test_multiple_paths_one_missing_returns_2(self):
        self.make_healthy()
        code, _, err = self.run_cli([str(self.root), str(self.root / "nope")])
        self.assertEqual(code, 2)
        self.assertIn("not a directory", err)

    def test_version_exits_zero(self):
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            with self.assertRaises(SystemExit) as ctx:
                main(["--version"])
        self.assertEqual(ctx.exception.code, 0)
        self.assertIn("repo-doctor", stdout.getvalue())

    def test_init_writes_default_config(self):
        code, out, _ = self.run_cli([str(self.root), "--init"])
        self.assertEqual(code, 0)
        config = self.root / ".repo-doctor.json"
        self.assertTrue(config.is_file())
        data = json.loads(config.read_text(encoding="utf-8"))
        self.assertEqual(data, {"ignore": [], "disable": [], "max_file_mb": 1.0, "fail_on": "error"})

    def test_init_existing_config_returns_2(self):
        self.make_healthy()
        write(self.root, ".repo-doctor.json", "{}")
        code, _, err = self.run_cli([str(self.root), "--init"])
        self.assertEqual(code, 2)
        self.assertIn("already exists", err)

    def test_init_missing_directory_returns_2(self):
        code, _, err = self.run_cli([str(self.root / "nope"), "--init"])
        self.assertEqual(code, 2)
        self.assertIn("not a directory", err)

    def test_init_config_is_usable(self):
        self.run_cli([str(self.root), "--init"])
        code, _, err = self.run_cli([str(self.root)])
        self.assertEqual(code, 1)
        self.assertNotIn("repo-doctor:", err)

    def test_output_flag_writes_report_to_file(self):
        self.make_healthy()
        write(self.root, "README.md", GOOD_README + "\n[bad](missing.md)\n")
        out_file = self.root / "report.md"
        code, out, _ = self.run_cli([str(self.root), "--format", "markdown", "--output", str(out_file)])
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        content = out_file.read_text(encoding="utf-8")
        self.assertIn("## repo-doctor report", content)
        self.assertIn("broken local link: missing.md", content)

    def test_output_flag_with_json(self):
        self.make_healthy()
        out_file = self.root / "report.json"
        code, out, _ = self.run_cli([str(self.root), "--format", "json", "--output", str(out_file)])
        self.assertEqual(code, 0)
        self.assertEqual(out, "")
        payload = json.loads(out_file.read_text(encoding="utf-8"))
        self.assertEqual(payload["summary"]["total"], 0)

    def test_output_unwritable_path_returns_2(self):
        self.make_healthy()
        bad = self.root / "no-such-dir" / "report.txt"
        code, _, err = self.run_cli([str(self.root), "--output", str(bad)])
        self.assertEqual(code, 2)
        self.assertIn("cannot write", err)

    def test_disable_check_flag(self):
        self.make_healthy()
        write(self.root, "notes.md", "token: " + "ghp_" + "a" * 36 + "\n")
        code, out, _ = self.run_cli([str(self.root)])
        self.assertEqual(code, 1)
        code, out, _ = self.run_cli([str(self.root), "--disable", "secrets"])
        self.assertEqual(code, 0)
        self.assertNotIn("secrets", out)

    def test_disable_unknown_check_returns_2(self):
        self.make_healthy()
        code, _, err = self.run_cli([str(self.root), "--disable", "nope"])
        self.assertEqual(code, 2)
        self.assertIn("unknown check name", err)

    def test_disable_merges_with_config(self):
        self.make_healthy()
        write(self.root, ".repo-doctor.json", json.dumps({"disable": ["secrets"]}))
        write(self.root, "notes.md", "token: " + "ghp_" + "a" * 36 + "\n")
        write(self.root, "big.bin", "x" * 500)
        code, out, _ = self.run_cli([str(self.root), "--disable", "large-files", "--max-file-mb", "0.0001"])
        self.assertEqual(code, 0)
        self.assertNotIn("secrets", out)
        self.assertNotIn("large-files", out)

    def test_fail_on_warning(self):
        write(self.root, "README.md", GOOD_README)
        write(self.root, "LICENSE", "MIT License\n")
        write(self.root, "CONTRIBUTING.md", "contributing\n")
        write(self.root, ".github/workflows/ci.yml", "name: ci\npermissions:\n  contents: read\n")
        code, out, _ = self.run_cli([str(self.root)])
        self.assertEqual(code, 0)
        self.assertIn("1 warning(s)", out)
        code, _, _ = self.run_cli([str(self.root), "--fail-on", "warning"])
        self.assertEqual(code, 1)

    def test_fail_on_info(self):
        write(self.root, "README.md", GOOD_README)
        write(self.root, "LICENSE", "MIT License\n")
        write(self.root, ".gitignore", "__pycache__/\n")
        write(self.root, "SECURITY.md", "security\n")
        write(self.root, ".github/workflows/ci.yml", "name: ci\npermissions:\n  contents: read\n")
        write(self.root, ".github/ISSUE_TEMPLATE/config.yml", "blank_issues_enabled: false\n")
        write(self.root, ".github/dependabot.yml", "version: 2\n")
        code, out, _ = self.run_cli([str(self.root)])
        self.assertEqual(code, 0)
        self.assertIn("1 info", out)
        code, _, _ = self.run_cli([str(self.root), "--fail-on", "warning"])
        self.assertEqual(code, 0)
        code, _, _ = self.run_cli([str(self.root), "--fail-on", "info"])
        self.assertEqual(code, 1)

    def test_fail_on_with_exit_zero(self):
        code, _, _ = self.run_cli([str(self.root), "--fail-on", "info", "--exit-zero"])
        self.assertEqual(code, 0)

    def test_fail_on_multiple_paths(self):
        self.make_healthy()
        with tempfile.TemporaryDirectory() as other_dir:
            other = Path(other_dir)
            write(other, "README.md", GOOD_README)
            write(other, "LICENSE", "MIT License\n")
            write(other, "CONTRIBUTING.md", "contributing\n")
            write(other, ".github/workflows/ci.yml", "name: ci\npermissions:\n  contents: read\n")
            code, _, _ = self.run_cli([str(self.root), str(other), "--fail-on", "warning"])
            self.assertEqual(code, 1)

    def test_format_github_outputs_annotations(self):
        self.make_healthy()
        write(self.root, "README.md", GOOD_README + "\n[bad](missing.md)\n")
        code, out, _ = self.run_cli([str(self.root), "--format", "github"])
        self.assertEqual(code, 1)
        self.assertIn("::error file=README.md,line=", out)
        self.assertIn("broken local link: missing.md", out)

    def test_format_github_healthy_repo_has_no_annotations(self):
        self.make_healthy()
        code, out, _ = self.run_cli([str(self.root), "--format", "github"])
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "")

    def test_format_github_multiple_paths(self):
        self.make_healthy()
        with tempfile.TemporaryDirectory() as other_dir:
            other = Path(other_dir)
            write(other, "README.md", "# broken\n\n[bad](missing.md)\n")
            code, out, _ = self.run_cli([str(self.root), str(other), "--format", "github"])
            self.assertEqual(code, 1)
            self.assertIn("::error file=README.md,line=3::broken local link: missing.md", out)

    def test_format_sarif_output(self):
        self.make_healthy()
        write(self.root, "README.md", GOOD_README + "\n[bad](missing.md)\n")
        code, out, _ = self.run_cli([str(self.root), "--format", "sarif"])
        self.assertEqual(code, 1)
        payload = json.loads(out)
        self.assertEqual(payload["version"], "2.1.0")
        self.assertEqual(payload["runs"][0]["results"][0]["ruleId"], "local-links")

    def test_format_sarif_multiple_paths(self):
        self.make_healthy()
        with tempfile.TemporaryDirectory() as other_dir:
            other = Path(other_dir)
            self.make_healthy_in(other)
            code, out, _ = self.run_cli([str(self.root), str(other), "--format", "sarif"])
            self.assertEqual(code, 0)
            payload = json.loads(out)
            self.assertEqual(len(payload["runs"]), 2)

    def test_disable_workflow_permissions(self):
        self.make_healthy()
        write(self.root, ".github/workflows/ci.yml", "name: ci\njobs:\n  test:\n    runs-on: ubuntu-latest\n")
        code, out, _ = self.run_cli([str(self.root)])
        self.assertEqual(code, 0)
        self.assertIn("workflow does not declare permissions", out)
        code, out, _ = self.run_cli([str(self.root), "--disable", "workflow-permissions"])
        self.assertEqual(code, 0)
        self.assertNotIn("workflow does not declare permissions", out)

    def test_write_baseline_and_filter_known(self):
        self.make_healthy()
        write(self.root, "README.md", GOOD_README + "\n[bad](missing.md)\n")
        baseline = self.root / "baseline.json"
        code, out, _ = self.run_cli([str(self.root), "--write-baseline", str(baseline)])
        self.assertEqual(code, 0)
        self.assertIn("wrote baseline", out)
        payload = json.loads(baseline.read_text(encoding="utf-8"))
        self.assertEqual(payload["version"], 1)
        self.assertEqual(len(payload["findings"]), 1)
        code, out, _ = self.run_cli([str(self.root), "--baseline", str(baseline)])
        self.assertEqual(code, 0)
        self.assertIn("no findings", out)
        write(self.root, "README.md", GOOD_README + "\n[bad](missing.md)\n[bad2](other.md)\n")
        code, out, _ = self.run_cli([str(self.root), "--baseline", str(baseline)])
        self.assertEqual(code, 1)
        self.assertIn("other.md", out)
        self.assertNotIn("missing.md", out)

    def test_baseline_missing_file_returns_2(self):
        self.make_healthy()
        code, _, err = self.run_cli([str(self.root), "--baseline", str(self.root / "nope.json")])
        self.assertEqual(code, 2)
        self.assertIn("cannot read baseline", err)

    def test_baseline_invalid_json_returns_2(self):
        self.make_healthy()
        bad = self.root / "bad.json"
        bad.write_text("{not json", encoding="utf-8")
        code, _, err = self.run_cli([str(self.root), "--baseline", str(bad)])
        self.assertEqual(code, 2)
        self.assertIn("invalid baseline JSON", err)

    def test_baseline_multiple_paths_returns_2(self):
        self.make_healthy()
        with tempfile.TemporaryDirectory() as other_dir:
            code, _, err = self.run_cli([str(self.root), other_dir, "--baseline", "b.json"])
        self.assertEqual(code, 2)
        self.assertIn("--baseline can only be used with a single path", err)

    def test_format_junit_output(self):
        self.make_healthy()
        write(self.root, "README.md", GOOD_README + "\n[bad](missing.md)\n")
        code, out, _ = self.run_cli([str(self.root), "--format", "junit"])
        self.assertEqual(code, 1)
        payload = ElementTree.fromstring(out)
        suite = payload.find("testsuite")
        self.assertEqual(suite.get("tests"), "1")
        self.assertEqual(suite.get("failures"), "1")
        case = suite.find("testcase")
        self.assertEqual(case.get("classname"), "repo-doctor.local-links")
        failure = case.find("failure")
        self.assertEqual(failure.get("type"), "error")
        self.assertIn("broken local link: missing.md", failure.get("message"))

    def test_format_junit_healthy_repo(self):
        self.make_healthy()
        code, out, _ = self.run_cli([str(self.root), "--format", "junit"])
        self.assertEqual(code, 0)
        suite = ElementTree.fromstring(out).find("testsuite")
        self.assertEqual(suite.get("tests"), "1")
        self.assertEqual(suite.get("failures"), "0")
        self.assertIsNone(suite.find("testcase/failure"))

    def test_format_junit_escapes_ampersand(self):
        self.make_healthy()
        write(self.root, "README.md", GOOD_README + "\n[bad](a&b.md)\n")
        code, out, _ = self.run_cli([str(self.root), "--format", "junit"])
        self.assertEqual(code, 1)
        failure = ElementTree.fromstring(out).find("testsuite/testcase/failure")
        self.assertIn("a&b.md", failure.get("message"))

    def test_format_html_output(self):
        self.make_healthy()
        write(self.root, "README.md", GOOD_README + "\n[bad](missing.md)\n")
        code, out, _ = self.run_cli([str(self.root), "--format", "html"])
        self.assertEqual(code, 1)
        self.assertTrue(out.startswith("<!DOCTYPE html>"))
        self.assertIn("<table>", out)
        self.assertIn("broken local link: missing.md", out)
        self.assertIn('class="sev-error"', out)

    def test_format_html_healthy_repo(self):
        self.make_healthy()
        code, out, _ = self.run_cli([str(self.root), "--format", "html"])
        self.assertEqual(code, 0)
        self.assertIn("no findings - repository looks healthy", out)
        self.assertNotIn("<table>", out)

    def test_format_html_escapes_markup(self):
        self.make_healthy()
        write(self.root, "README.md", GOOD_README + "\n[bad](docs/a&b.md)\n")
        code, out, _ = self.run_cli([str(self.root), "--format", "html"])
        self.assertEqual(code, 1)
        self.assertIn("docs/a&amp;b.md", out)
        self.assertNotIn("a&b.md", out)

    def test_format_html_escapes_finding_fields(self):
        from repo_doctor.checks import Finding, format_html

        html = format_html([(Path("/repo"), [Finding("secrets", "error", "a<b>.md", "possible <script> alert", line=3)])])
        self.assertIn("a&lt;b&gt;.md", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>", html)
        self.assertIn('class="sev-error"', html)

    def test_format_html_multiple_paths(self):
        self.make_healthy()
        with tempfile.TemporaryDirectory() as other_dir:
            other = Path(other_dir)
            self.make_healthy_in(other)
            code, out, _ = self.run_cli([str(self.root), str(other), "--format", "html"])
            self.assertEqual(code, 0)
            self.assertEqual(out.count("<h2>"), 2)

    def test_format_junit_multiple_paths(self):
        self.make_healthy()
        with tempfile.TemporaryDirectory() as other_dir:
            other = Path(other_dir)
            self.make_healthy_in(other)
            code, out, _ = self.run_cli([str(self.root), str(other), "--format", "junit"])
            self.assertEqual(code, 0)
            payload = ElementTree.fromstring(out)
            self.assertEqual(len(payload.findall("testsuite")), 2)
            self.assertEqual(payload.get("tests"), "2")


if __name__ == "__main__":
    unittest.main()
