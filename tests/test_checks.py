import json
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

from repo_doctor.checks import (
    Finding,
    check_docs_index,
    check_gitignore_content,
    check_large_files,
    check_license_content,
    check_license_mismatch,
    check_local_links,
    check_markdown_fences,
    check_markdown_headings,
    check_markdown_tables,
    check_package_fields,
    check_package_scripts,
    check_community_files,
    check_merge_conflicts,
    check_readme_image_alt,
    check_readme_sections,
    check_readme_title,
    check_required_files,
    check_secrets,
    check_stale_counts,
    check_workflow_action_refs,
    check_workflow_deprecated_commands,
    check_workflow_job_timeout,
    check_workflow_pull_request_target,
    check_workflow_paths,
    check_workflow_permissions,
    baseline_payload,
    extract_headings,
    filter_new_findings,
    load_baseline,
    format_github,
    format_junit,
    format_report,
    format_sarif,
    run_all,
    summarize,
)


def write(root: Path, rel: str, content: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


GOOD_README = (
    "# demo\n\n"
    "## 快速开始\n\n安装说明\n\n"
    "## 用法\n\n用法说明\n\n"
    "## 贡献\n\n贡献说明\n\n"
    "## 许可证\n\nMIT\n"
)


class RepoFixture(unittest.TestCase):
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


class CommunityFilesTests(RepoFixture):
    def test_healthy_repo_has_no_community_findings(self):
        self.make_healthy()
        self.assertEqual(check_community_files(self.root), [])

    def test_missing_security_policy_reported(self):
        self.make_healthy()
        (self.root / "SECURITY.md").unlink()
        findings = check_community_files(self.root)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].severity, "info")
        self.assertIn("SECURITY.md", findings[0].message)

    def test_docs_security_policy_counts(self):
        self.make_healthy()
        (self.root / "SECURITY.md").unlink()
        write(self.root, "docs/SECURITY.md", "security\n")
        self.assertEqual(check_community_files(self.root), [])

    def test_missing_issue_templates_reported(self):
        self.make_healthy()
        (self.root / ".github/ISSUE_TEMPLATE/config.yml").unlink()
        findings = check_community_files(self.root)
        self.assertEqual(len(findings), 1)
        self.assertIn("ISSUE_TEMPLATE", findings[0].message)

    def test_missing_dependabot_reported(self):
        self.make_healthy()
        (self.root / ".github/dependabot.yml").unlink()
        findings = check_community_files(self.root)
        self.assertEqual(len(findings), 1)
        self.assertIn("dependabot", findings[0].message)

    def test_dependabot_yaml_counts(self):
        self.make_healthy()
        (self.root / ".github/dependabot.yml").unlink()
        write(self.root, ".github/dependabot.yaml", "version: 2\n")
        self.assertEqual(check_community_files(self.root), [])

    def test_run_all_and_disable(self):
        self.make_healthy()
        (self.root / "SECURITY.md").unlink()
        checks = {finding.check for finding in run_all(self.root)}
        self.assertIn("community-files", checks)
        checks = {finding.check for finding in run_all(self.root, disabled=["community-files"])}
        self.assertNotIn("community-files", checks)


class RequiredFilesTests(RepoFixture):
    def test_healthy_repo_has_no_findings(self):
        self.make_healthy()
        self.assertEqual(check_required_files(self.root), [])
        self.assertEqual(check_readme_sections(self.root), [])
        self.assertEqual(check_local_links(self.root), [])
        self.assertEqual(check_secrets(self.root), [])
        self.assertEqual(check_large_files(self.root), [])
        self.assertEqual(run_all(self.root), [])

    def test_missing_readme_is_error(self):
        self.make_healthy()
        (self.root / "README.md").unlink()
        findings = check_required_files(self.root)
        self.assertIn(("error", "missing README file"), [(f.severity, f.message) for f in findings])

    def test_missing_license_is_error(self):
        self.make_healthy()
        (self.root / "LICENSE").unlink()
        findings = check_required_files(self.root)
        self.assertTrue(any(f.severity == "error" and "LICENSE" in f.message for f in findings))

    def test_missing_gitignore_is_warning(self):
        self.make_healthy()
        (self.root / ".gitignore").unlink()
        findings = check_required_files(self.root)
        self.assertTrue(any(f.severity == "warning" and ".gitignore" in f.message for f in findings))

    def test_missing_ci_is_warning(self):
        self.make_healthy()
        (self.root / ".github/workflows/ci.yml").unlink()
        findings = check_required_files(self.root)
        self.assertTrue(any(f.severity == "warning" and "CI" in f.message for f in findings))

    def test_missing_contributing_is_info(self):
        self.make_healthy()
        (self.root / "CONTRIBUTING.md").unlink()
        findings = check_required_files(self.root)
        self.assertTrue(any(f.severity == "info" and "CONTRIBUTING" in f.message for f in findings))


class GitignoreContentTests(RepoFixture):
    def test_patterns_pass(self):
        write(self.root, ".gitignore", "__pycache__/\n*.pyc\n")
        self.assertEqual(check_gitignore_content(self.root), [])

    def test_comments_only_reported(self):
        write(self.root, ".gitignore", "# build output\n\n")
        findings = check_gitignore_content(self.root)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].check, "gitignore-content")
        self.assertEqual(findings[0].severity, "warning")
        self.assertEqual(findings[0].message, ".gitignore has no patterns")

    def test_empty_file_reported(self):
        write(self.root, ".gitignore", "")
        findings = check_gitignore_content(self.root)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].message, ".gitignore has no patterns")

    def test_missing_gitignore_not_reported(self):
        self.assertEqual(check_gitignore_content(self.root), [])


class LicenseContentTests(RepoFixture):
    def test_mit_license_passes(self):
        write(self.root, "LICENSE", "MIT License\n\nCopyright (c) 2027 demo\n")
        self.assertEqual(check_license_content(self.root), [])

    def test_all_rights_reserved_passes(self):
        write(self.root, "LICENSE", "Copyright (c) 2027 demo\n\nAll rights reserved.\n")
        self.assertEqual(check_license_content(self.root), [])

    def test_empty_license_reported(self):
        write(self.root, "LICENSE", "  \n")
        findings = check_license_content(self.root)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].severity, "warning")
        self.assertEqual(findings[0].path, "LICENSE")
        self.assertIn("empty", findings[0].message)

    def test_unrecognized_license_reported(self):
        write(self.root, "LICENSE", "TODO: choose a license\n")
        findings = check_license_content(self.root)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].severity, "warning")
        self.assertIn("no recognizable license", findings[0].message)

    def test_missing_license_ignored(self):
        self.assertEqual(check_license_content(self.root), [])


class LicenseMismatchTests(RepoFixture):
    def test_matching_license_passes(self):
        write(self.root, "package.json", '{"name": "demo", "license": "MIT"}\n')
        write(self.root, "LICENSE", "MIT License\n\nCopyright (c) 2027 demo\n")
        self.assertEqual(check_license_mismatch(self.root), [])

    def test_mismatched_license_reported(self):
        write(self.root, "package.json", '{"name": "demo", "license": "Apache-2.0"}\n')
        write(self.root, "LICENSE", "MIT License\n\nCopyright (c) 2027 demo\n")
        findings = check_license_mismatch(self.root)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].check, "license-mismatch")
        self.assertEqual(findings[0].severity, "warning")
        self.assertEqual(findings[0].path, "LICENSE")
        self.assertEqual(findings[0].message, "package.json license Apache-2.0 does not match LICENSE content")

    def test_license_object_type_supported(self):
        write(self.root, "package.json", '{"name": "demo", "license": {"type": "ISC"}}\n')
        write(self.root, "LICENSE", "ISC License\n")
        self.assertEqual(check_license_mismatch(self.root), [])

    def test_unlicensed_and_expression_skipped(self):
        write(self.root, "LICENSE", "MIT License\n")
        write(self.root, "package.json", '{"name": "demo", "license": "UNLICENSED"}\n')
        self.assertEqual(check_license_mismatch(self.root), [])
        write(self.root, "package.json", '{"name": "demo", "license": "MIT OR Apache-2.0"}\n')
        self.assertEqual(check_license_mismatch(self.root), [])

    def test_invalid_or_missing_package_json_skipped(self):
        write(self.root, "LICENSE", "MIT License\n")
        write(self.root, "package.json", "{not json\n")
        self.assertEqual(check_license_mismatch(self.root), [])
        (self.root / "package.json").unlink()
        self.assertEqual(check_license_mismatch(self.root), [])

    def test_run_all_includes_and_disable_skips(self):
        write(self.root, "package.json", '{"name": "demo", "license": "Apache-2.0"}\n')
        write(self.root, "LICENSE", "MIT License\n")
        checks = {finding.check for finding in run_all(self.root)}
        self.assertIn("license-mismatch", checks)
        checks = {finding.check for finding in run_all(self.root, disabled=["license-mismatch"])}
        self.assertNotIn("license-mismatch", checks)


class ReadmeSectionTests(RepoFixture):
    def test_missing_usage_section(self):
        write(self.root, "README.md", "# demo\n\n## 快速开始\n\n## 贡献\n\n## 许可证\n")
        findings = check_readme_sections(self.root)
        self.assertEqual(len(findings), 1)
        self.assertIn("usage", findings[0].message)

    def test_missing_contributing_section(self):
        write(self.root, "README.md", "# demo\n\n## Quick Start\n\n## Usage\n\n## License\n")
        findings = check_readme_sections(self.root)
        self.assertEqual(len(findings), 1)
        self.assertIn("contributing", findings[0].message)

    def test_headings_inside_code_fence_ignored(self):
        text = "## Real\n```\n## Fake\n```\n## After\n"
        self.assertEqual(extract_headings(text), ["real", "after"])

    def test_missing_readme_returns_no_section_findings(self):
        self.assertEqual(check_readme_sections(self.root), [])

    def test_non_markdown_readme_skipped(self):
        write(self.root, "README.rst", "Demo\n====\n\nInstall\n-------\n")
        self.assertEqual(check_readme_sections(self.root), [])


class ReadmeTitleTests(RepoFixture):
    def test_missing_h1_reports_warning(self):
        write(self.root, "README.md", "## demo\n\n## 快速开始\n")
        findings = check_readme_title(self.root)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].check, "readme-title")
        self.assertEqual(findings[0].severity, "warning")
        self.assertIn("does not start with an H1 title", findings[0].message)

    def test_starts_with_h1_passes(self):
        write(self.root, "README.md", "# demo\n\n## 用法\n")
        self.assertEqual(check_readme_title(self.root), [])

    def test_h1_after_body_reports_warning(self):
        write(self.root, "README.md", "intro paragraph\n\n# demo\n")
        findings = check_readme_title(self.root)
        self.assertEqual(len(findings), 1)
        self.assertIn("does not start with an H1 title", findings[0].message)

    def test_missing_readme_returns_no_findings(self):
        self.assertEqual(check_readme_title(self.root), [])

    def test_non_markdown_readme_skipped(self):
        write(self.root, "README.rst", "Demo\n====\n\nInstall\n-------\n")
        self.assertEqual(check_readme_title(self.root), [])


class ReadmeImageAltTests(RepoFixture):
    def test_empty_alt_reports_warning_with_line(self):
        write(self.root, "README.md", "# demo\n\n![](docs/a.png)\n")
        findings = check_readme_image_alt(self.root)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].check, "readme-image-alt")
        self.assertEqual(findings[0].severity, "warning")
        self.assertEqual(findings[0].path, "README.md")
        self.assertEqual(findings[0].line, 3)
        self.assertIn("image has no alt text: docs/a.png", findings[0].message)

    def test_alt_text_passes(self):
        write(self.root, "README.md", '# demo\n\n![截图](docs/a.png)\n\n<img alt="截图" src="docs/a.png">\n')
        self.assertEqual(check_readme_image_alt(self.root), [])

    def test_whitespace_alt_reports(self):
        write(self.root, "README.md", "# demo\n\n![  ](docs/a.png)\n")
        findings = check_readme_image_alt(self.root)
        self.assertEqual(len(findings), 1)
        self.assertIn("image has no alt text: docs/a.png", findings[0].message)

    def test_html_img_without_alt_reports(self):
        write(
            self.root,
            "README.md",
            '# demo\n\n<img src="docs/a.png">\n\n<img alt="" src="docs/b.png">\n\n<img data-alt="x" src="docs/c.png">\n',
        )
        findings = check_readme_image_alt(self.root)
        self.assertEqual(len(findings), 3)
        self.assertTrue(all(finding.message == "HTML <img> has no alt text" for finding in findings))
        self.assertEqual([finding.line for finding in findings], [3, 5, 7])

    def test_code_fence_and_inline_code_ignored(self):
        write(self.root, "README.md", "# demo\n\n```\n![](docs/a.png)\n```\n\n`![](docs/b.png)`\n")
        self.assertEqual(check_readme_image_alt(self.root), [])

    def test_missing_readme_and_non_markdown_skipped(self):
        self.assertEqual(check_readme_image_alt(self.root), [])
        write(self.root, "README.rst", "Demo\n====\n\n.. image:: docs/a.png\n")
        self.assertEqual(check_readme_image_alt(self.root), [])


class LocalLinkTests(RepoFixture):
    def test_valid_local_link(self):
        write(self.root, "docs/guide.md", "# guide\n")
        write(self.root, "README.md", "see [guide](docs/guide.md)\n")
        self.assertEqual(check_local_links(self.root), [])

    def test_broken_local_link_reports_line(self):
        write(self.root, "README.md", "intro\nsee [guide](docs/missing.md)\n")
        findings = check_local_links(self.root)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].severity, "error")
        self.assertEqual(findings[0].line, 2)
        self.assertIn("docs/missing.md", findings[0].message)

    def test_external_and_anchor_links_ignored(self):
        write(self.root, "README.md", "[a](https://example.com) [b](mailto:hi@example.com) [c](#section)\n")
        self.assertEqual(check_local_links(self.root), [])

    def test_link_with_anchor_checks_file_part(self):
        write(self.root, "docs/guide.md", "# guide\n")
        write(self.root, "README.md", "[ok](docs/guide.md#part) [bad](docs/other.md#part)\n")
        findings = check_local_links(self.root)
        self.assertEqual(len(findings), 1)
        self.assertIn("docs/other.md", findings[0].message)

    def test_non_markdown_files_not_scanned_for_links(self):
        write(self.root, "notes.txt", "[bad](missing.md)\n")
        self.assertEqual(check_local_links(self.root), [])

    def test_links_inside_fenced_code_block_ignored(self):
        write(self.root, "README.md", "text\n```markdown\n[x](missing.md)\n```\n")
        self.assertEqual(check_local_links(self.root), [])

    def test_links_inside_tilde_fence_ignored(self):
        write(self.root, "README.md", "~~~\n[x](missing.md)\n~~~\n")
        self.assertEqual(check_local_links(self.root), [])

    def test_real_link_after_fence_still_reported(self):
        write(self.root, "README.md", "```\n[x](missing.md)\n```\n[y](gone.md)\n")
        findings = check_local_links(self.root)
        self.assertEqual(len(findings), 1)
        self.assertIn("gone.md", findings[0].message)
        self.assertEqual(findings[0].line, 4)

    def test_links_inside_inline_code_ignored(self):
        write(self.root, "README.md", "call `TOOLS[name](arguments)` or `[x](missing.md)`\n")
        self.assertEqual(check_local_links(self.root), [])

    def test_real_link_next_to_inline_code_still_reported(self):
        write(self.root, "README.md", "`code` and [x](missing.md)\n")
        findings = check_local_links(self.root)
        self.assertEqual(len(findings), 1)

    def test_inline_code_containing_backticks_stripped(self):
        write(self.root, "README.md", "use ` ``` ` then `[x](missing.md)`\n")
        self.assertEqual(check_local_links(self.root), [])

    def test_reference_style_definition_valid(self):
        write(self.root, "docs/guide.md", "# guide\n")
        write(self.root, "README.md", "see [guide][g]\n\n[g]: docs/guide.md\n")
        self.assertEqual(check_local_links(self.root), [])

    def test_reference_style_definition_broken(self):
        write(self.root, "README.md", "see [guide][g]\n\n[g]: docs/missing.md\n")
        findings = check_local_links(self.root)
        self.assertEqual(len(findings), 1)
        self.assertIn("docs/missing.md", findings[0].message)
        self.assertEqual(findings[0].line, 3)

    def test_reference_definition_with_title_and_angle_brackets(self):
        write(self.root, "docs/guide.md", "# guide\n")
        write(self.root, "README.md", '[g]: <docs/guide.md> "Guide"\n[h]: <docs/other.md> "Other"\n')
        findings = check_local_links(self.root)
        self.assertEqual(len(findings), 1)
        self.assertIn("docs/other.md", findings[0].message)

    def test_reference_definition_external_ignored(self):
        write(self.root, "README.md", "[site]: https://example.com\n[anchor]: #section\n")
        self.assertEqual(check_local_links(self.root), [])

    def test_reference_definition_inside_code_block_ignored(self):
        write(self.root, "README.md", "```\n[g]: missing.md\n```\n")
        self.assertEqual(check_local_links(self.root), [])

    def test_html_img_missing_local_file_reported(self):
        write(self.root, "README.md", 'intro\n<img src="images/missing.png" alt="logo">\n')
        findings = check_local_links(self.root)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].line, 2)
        self.assertIn("images/missing.png", findings[0].message)

    def test_html_link_existing_local_file_ok(self):
        write(self.root, "docs/guide.md", "# guide\n")
        write(self.root, "README.md", '<a href="docs/guide.md">guide</a>\n')
        self.assertEqual(check_local_links(self.root), [])

    def test_html_single_quoted_src_reported(self):
        write(self.root, "README.md", "<img src='images/gone.png'>\n")
        findings = check_local_links(self.root)
        self.assertEqual(len(findings), 1)
        self.assertIn("images/gone.png", findings[0].message)

    def test_html_external_and_data_uris_ignored(self):
        write(
            self.root,
            "README.md",
            '<a href="https://example.com">site</a>\n'
            '<img src="data:image/png;base64,AAAA">\n'
            '<img src="//cdn.example.com/logo.png">\n',
        )
        self.assertEqual(check_local_links(self.root), [])

    def test_markdown_extension_files_are_scanned(self):
        write(self.root, "notes.markdown", "[bad](missing.md)\n")
        findings = check_local_links(self.root)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].path, "notes.markdown")
        self.assertIn("missing.md", findings[0].message)

    def test_markdown_data_uri_and_protocol_relative_links_ignored(self):
        write(self.root, "README.md", "![x](data:image/png;base64,AAAA) [p](//example.com/page)\n")
        self.assertEqual(check_local_links(self.root), [])

    def test_html_link_inside_inline_code_ignored(self):
        write(self.root, "README.md", 'use `<img src="missing.png">` here\n')
        self.assertEqual(check_local_links(self.root), [])


class MarkdownFenceTests(RepoFixture):
    def test_closed_fences_pass(self):
        write(self.root, "README.md", "# demo\n\n```python\nprint(1)\n```\n")
        self.assertEqual(check_markdown_fences(self.root), [])

    def test_unclosed_fence_reports_warning_with_line(self):
        write(self.root, "README.md", "# demo\n\n```python\nprint(1)\n")
        findings = check_markdown_fences(self.root)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].check, "markdown-fences")
        self.assertEqual(findings[0].severity, "warning")
        self.assertEqual(findings[0].path, "README.md")
        self.assertEqual(findings[0].line, 3)
        self.assertEqual(findings[0].message, "unclosed code fence opened at line 3")

    def test_tilde_fence_closed_passes(self):
        write(self.root, "docs/guide.md", "~~~\ncode\n~~~\n")
        self.assertEqual(check_markdown_fences(self.root), [])

    def test_mismatched_fence_char_reports_unclosed(self):
        write(self.root, "README.md", "```\ncode\n~~~\n")
        findings = check_markdown_fences(self.root)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].line, 1)

    def test_ignore_pattern_skips_file(self):
        write(self.root, "docs/generated.md", "```\ncode\n")
        self.assertEqual(check_markdown_fences(self.root, ignore=("docs/generated.md",)), [])


class MarkdownTableTests(RepoFixture):
    def test_matching_table_passes(self):
        write(self.root, "README.md", "# demo\n\n| a | b |\n| --- | --- |\n| 1 | 2 |\n")
        self.assertEqual(check_markdown_tables(self.root), [])

    def test_header_more_columns_reports_warning_with_line(self):
        write(self.root, "README.md", "# demo\n\n| a | b | c |\n| --- | --- |\n")
        findings = check_markdown_tables(self.root)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].check, "markdown-tables")
        self.assertEqual(findings[0].severity, "warning")
        self.assertEqual(findings[0].line, 3)
        self.assertEqual(findings[0].message, "table header has 3 columns but separator has 2")

    def test_separator_more_columns_reported(self):
        write(self.root, "docs/guide.md", "| a | b |\n| --- | --- | --- |\n")
        findings = check_markdown_tables(self.root)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].message, "table header has 2 columns but separator has 3")

    def test_table_inside_code_fence_ignored(self):
        write(self.root, "README.md", "```text\n| a | b |\n| --- | --- | --- |\n```\n")
        self.assertEqual(check_markdown_tables(self.root), [])

    def test_escaped_pipe_not_counted(self):
        write(self.root, "README.md", "| a \\| b | c |\n| --- | --- |\n")
        self.assertEqual(check_markdown_tables(self.root), [])

    def test_ignore_pattern_skips_file(self):
        write(self.root, "docs/generated.md", "| a | b |\n| --- | --- | --- |\n")
        self.assertEqual(check_markdown_tables(self.root, ignore=("docs/generated.md",)), [])


class MarkdownHeadingTests(RepoFixture):
    def test_valid_hierarchy_passes(self):
        write(self.root, "README.md", "# demo\n\n## 用法\n\n### 细节\n\n## 贡献\n\n# 附录\n")
        self.assertEqual(check_markdown_headings(self.root), [])

    def test_skipped_level_reported_with_line(self):
        write(self.root, "docs/guide.md", "# guide\n\n### too deep\n")
        findings = check_markdown_headings(self.root)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].check, "markdown-headings")
        self.assertEqual(findings[0].severity, "warning")
        self.assertEqual(findings[0].path, "docs/guide.md")
        self.assertEqual(findings[0].line, 3)
        self.assertEqual(findings[0].message, "heading level jumps from 1 to 3")

    def test_first_heading_may_start_anywhere(self):
        write(self.root, "README.md", "### deep start\n\n## less deep\n")
        self.assertEqual(check_markdown_headings(self.root), [])

    def test_heading_inside_code_fence_ignored(self):
        write(self.root, "README.md", "```markdown\n# a\n### c\n```\n")
        self.assertEqual(check_markdown_headings(self.root), [])

    def test_hash_without_space_is_not_heading(self):
        write(self.root, "README.md", "#tag\n### first real heading\n")
        self.assertEqual(check_markdown_headings(self.root), [])

    def test_ignore_pattern_skips_file(self):
        write(self.root, "docs/generated.md", "# a\n### c\n")
        self.assertEqual(check_markdown_headings(self.root, ignore=("docs/generated.md",)), [])

    def test_disable_and_run_all(self):
        write(self.root, "README.md", "# a\n### c\n")
        checks = {finding.check for finding in run_all(self.root)}
        self.assertIn("markdown-headings", checks)
        checks = {finding.check for finding in run_all(self.root, disabled=["markdown-headings"])}
        self.assertNotIn("markdown-headings", checks)


class SecretTests(RepoFixture):
    def test_aws_access_key_detected(self):
        write(self.root, "config.txt", "key = " + "AKIA" + "ABCDEFGHIJKLMNOP" + "\n")
        findings = check_secrets(self.root)
        self.assertEqual(len(findings), 1)
        self.assertIn("aws-access-key", findings[0].message)
        self.assertEqual(findings[0].line, 1)

    def test_github_token_detected(self):
        write(self.root, "notes.md", "token: " + "ghp_" + "a" * 36 + "\n")
        findings = check_secrets(self.root)
        self.assertTrue(any("github-token" in f.message for f in findings))

    def test_github_oauth_and_user_tokens_detected(self):
        write(
            self.root,
            "notes.md",
            "token: " + "gho_" + "b" * 30 + "\n" + "token: " + "ghu_" + "c" * 30 + "\n",
        )
        findings = check_secrets(self.root)
        self.assertEqual(len(findings), 2)
        self.assertTrue(all("github-token" in f.message for f in findings))

    def test_npm_token_detected(self):
        write(self.root, "notes.md", "token: " + "npm_" + "d" * 36 + "\n")
        findings = check_secrets(self.root)
        self.assertTrue(any("npm-token" in f.message for f in findings))

    def test_slack_webhook_detected(self):
        write(
            self.root,
            "notes.txt",
            "url: " + "https://hooks.slack.com/" + "services/T00000000/B00000000/" + "e" * 24 + "\n",
        )
        findings = check_secrets(self.root)
        self.assertTrue(any("slack-webhook" in f.message for f in findings))

    def test_gitlab_token_detected(self):
        write(self.root, "notes.md", "token: " + "glpat-" + "a" * 20 + "\n")
        findings = check_secrets(self.root)
        self.assertTrue(any("gitlab-token" in f.message for f in findings))

    def test_google_api_key_detected(self):
        write(self.root, "notes.md", "key: " + "AIza" + "b" * 35 + "\n")
        findings = check_secrets(self.root)
        self.assertTrue(any("google-api-key" in f.message for f in findings))

    def test_stripe_secret_key_detected(self):
        write(self.root, "notes.md", "key: " + "sk_" + "live_" + "c" * 24 + "\n")
        findings = check_secrets(self.root)
        self.assertTrue(any("stripe-secret-key" in f.message for f in findings))

    def test_anthropic_api_key_detected(self):
        write(self.root, "notes.md", "key: " + "sk-" + "ant-" + "d" * 24 + "\n")
        findings = check_secrets(self.root)
        self.assertTrue(any("anthropic-api-key" in f.message for f in findings))

    def test_openai_project_key_detected(self):
        write(self.root, "notes.md", "key: " + "sk-" + "proj-" + "a" * 24 + "\n")
        findings = check_secrets(self.root)
        self.assertTrue(any("openai-api-key" in f.message for f in findings))

    def test_pypi_token_detected(self):
        write(self.root, "notes.md", "token: " + "pypi-" + "b" * 24 + "\n")
        findings = check_secrets(self.root)
        self.assertTrue(any("pypi-token" in f.message for f in findings))

    def test_huggingface_token_detected(self):
        write(self.root, "notes.md", "token: " + "hf_" + "c" * 24 + "\n")
        findings = check_secrets(self.root)
        self.assertTrue(any("huggingface-token" in f.message for f in findings))

    def test_discord_webhook_detected(self):
        write(
            self.root,
            "notes.txt",
            "url: " + "https://discord.com/" + "api/webhooks/" + "1" * 18 + "/" + "e" * 32 + "\n",
        )
        findings = check_secrets(self.root)
        self.assertTrue(any("discord-webhook" in f.message for f in findings))

    def test_private_key_block_detected(self):
        write(self.root, "key.txt", "-----BEGIN RSA " + "PRIVATE KEY-----\n")
        findings = check_secrets(self.root)
        self.assertTrue(any("private-key-block" in f.message for f in findings))

    def test_binary_files_skipped(self):
        (self.root / "image.png").write_bytes(b"AKIA" + b"ABCDEFGHIJKLMNOP")
        self.assertEqual(check_secrets(self.root), [])

    def test_skipped_directories(self):
        write(self.root, ".git/config", "AKIA" + "ABCDEFGHIJKLMNOP" + "\n")
        self.assertEqual(check_secrets(self.root), [])

    def test_plain_text_is_not_flagged(self):
        write(self.root, "README.md", "no secrets here\n")
        self.assertEqual(check_secrets(self.root), [])


class MergeConflictTests(RepoFixture):
    def test_conflict_markers_detected(self):
        write(self.root, "app.py", "<<<<<<< HEAD\nours\n=======\ntheirs\n>>>>>>> feature\n")
        findings = check_merge_conflicts(self.root)
        self.assertEqual([f.line for f in findings], [1, 5])
        self.assertTrue(all(f.severity == "error" for f in findings))
        self.assertIn("<<<<<<<", findings[0].message)
        self.assertIn(">>>>>>>", findings[1].message)

    def test_diff3_base_marker_detected(self):
        write(self.root, "notes.txt", "||||||| merged common ancestors\n")
        findings = check_merge_conflicts(self.root)
        self.assertEqual(len(findings), 1)
        self.assertIn("|||||||", findings[0].message)

    def test_separator_line_not_flagged(self):
        write(self.root, "README.md", "Title\n=======\n")
        self.assertEqual(check_merge_conflicts(self.root), [])

    def test_inline_marker_text_not_flagged(self):
        write(self.root, "notes.txt", "the text mentions <<<<<<< in a sentence\n")
        self.assertEqual(check_merge_conflicts(self.root), [])

    def test_binary_files_skipped(self):
        (self.root / "data.bin").write_bytes(b"\x00<<<<<<< HEAD\n")
        self.assertEqual(check_merge_conflicts(self.root), [])

    def test_any_text_extension_scanned(self):
        write(self.root, "index.html", "<p>ok</p>\n<<<<<<< HEAD\n")
        findings = check_merge_conflicts(self.root)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].path, "index.html")
        self.assertEqual(findings[0].line, 2)

    def test_conflict_check_can_be_disabled(self):
        write(self.root, "app.py", "<<<<<<< HEAD\n")
        findings = run_all(self.root, disabled=["merge-conflicts"])
        self.assertFalse(any(f.check == "merge-conflicts" for f in findings))


class StaleCountTests(RepoFixture):
    def test_matching_count_has_no_findings(self):
        write(self.root, "docs/a.md", "# a\n")
        write(self.root, "docs/b.md", "# b\n")
        write(self.root, "README.md", 'total: 2 <!-- repo-doctor:count 2 "docs/*.md" -->\n')
        self.assertEqual(check_stale_counts(self.root), [])

    def test_mismatched_count_reports_line(self):
        write(self.root, "docs/a.md", "# a\n")
        write(self.root, "README.md", 'intro\ntotal: 5 <!-- repo-doctor:count 5 "docs/*.md" -->\n')
        findings = check_stale_counts(self.root)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].severity, "error")
        self.assertEqual(findings[0].line, 2)
        self.assertIn("expected 5, matched 1", findings[0].message)

    def test_recursive_glob_counts_nested_files(self):
        write(self.root, "2026/01-January/python/a.md", "# a\n")
        write(self.root, "2026/02-February/python/b.md", "# b\n")
        write(self.root, "2026/top.md", "# top\n")
        write(self.root, "README.md", 'total: 3 <!-- repo-doctor:count 3 "2026/**/*.md" -->\n')
        self.assertEqual(check_stale_counts(self.root), [])

    def test_multiple_globs_are_deduplicated(self):
        write(self.root, "docs/a.md", "# a\n")
        write(self.root, "docs/b.md", "# b\n")
        write(self.root, "README.md", 'total: 2 <!-- repo-doctor:count 2 "docs/*.md" "docs/a.md" -->\n')
        self.assertEqual(check_stale_counts(self.root), [])

    def test_marker_inside_code_block_ignored(self):
        write(self.root, "README.md", '```\n<!-- repo-doctor:count 9 "docs/*.md" -->\n```\n')
        self.assertEqual(check_stale_counts(self.root), [])

    def test_invalid_pattern_reported(self):
        write(self.root, "README.md", 'total: 1 <!-- repo-doctor:count 1 "../outside/*.md" -->\n')
        findings = check_stale_counts(self.root)
        self.assertEqual(len(findings), 1)
        self.assertIn("invalid count pattern", findings[0].message)

    def test_stale_counts_can_be_disabled(self):
        write(self.root, "README.md", 'total: 9 <!-- repo-doctor:count 9 "docs/*.md" -->\n')
        findings = run_all(self.root, disabled=["stale-counts"])
        self.assertFalse(any(f.check == "stale-counts" for f in findings))


class LargeFileTests(RepoFixture):
    def test_large_file_flagged(self):
        (self.root / "big.bin").write_bytes(b"x" * 2000)
        findings = check_large_files(self.root, max_bytes=1000)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].severity, "warning")
        self.assertIn("2000 bytes", findings[0].message)

    def test_small_file_not_flagged(self):
        (self.root / "small.bin").write_bytes(b"x" * 500)
        self.assertEqual(check_large_files(self.root, max_bytes=1000), [])

    def test_build_cache_dirs_skipped(self):
        cache = self.root / ".gradle" / "8.9"
        cache.mkdir(parents=True)
        (cache / "cache.bin").write_bytes(b"x" * 2000)
        self.assertEqual(check_large_files(self.root, max_bytes=1000), [])

    def test_pio_build_dir_skipped(self):
        pio = self.root / ".pio" / "libdeps" / "esp32s3" / "ArduinoJson"
        pio.mkdir(parents=True)
        (pio / "README.md").write_text("[bad](CHANGELOG.md)\n", encoding="utf-8")
        (pio / "cache.bin").write_bytes(b"x" * 2000)
        self.assertEqual(check_local_links(self.root), [])
        self.assertEqual(check_large_files(self.root, max_bytes=1000), [])


class WorkflowActionRefTests(RepoFixture):
    def test_tag_sha_local_and_docker_refs_pass(self):
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\npermissions:\n  contents: read\njobs:\n  test:\n    steps:\n"
            "      - uses: actions/checkout@v7\n"
            "      - uses: actions/setup-python@a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2\n"
            "      - uses: ./local-action\n"
            "      - uses: docker://alpine:3.18\n",
        )
        self.assertEqual(check_workflow_action_refs(self.root), [])

    def test_moving_branch_ref_reported(self):
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\njobs:\n  test:\n    steps:\n      - uses: actions/checkout@main # floating\n",
        )
        findings = check_workflow_action_refs(self.root)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].check, "workflow-action-refs")
        self.assertEqual(findings[0].severity, "warning")
        self.assertEqual(findings[0].path, ".github/workflows/ci.yml")
        self.assertEqual(findings[0].line, 5)
        self.assertIn("uses a moving branch ref", findings[0].message)

    def test_refs_heads_and_master_reported(self):
        write(
            self.root,
            ".github/workflows/ci.yaml",
            "name: ci\njobs:\n  test:\n    steps:\n"
            "      - uses: actions/checkout@refs/heads/main\n"
            "      - uses: actions/setup-node@master\n",
        )
        findings = check_workflow_action_refs(self.root)
        self.assertEqual([finding.line for finding in findings], [5, 6])

    def test_missing_ref_reported(self):
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\njobs:\n  test:\n    steps:\n      - uses: actions/checkout\n",
        )
        findings = check_workflow_action_refs(self.root)
        self.assertEqual(len(findings), 1)
        self.assertIn("has no @ref", findings[0].message)
        self.assertEqual(findings[0].line, 5)

    def test_commented_and_expression_uses_ignored(self):
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\njobs:\n  test:\n    steps:\n"
            "      # - uses: actions/checkout@main\n"
            "      - uses: owner/repo@${{ inputs.ref }}\n",
        )
        self.assertEqual(check_workflow_action_refs(self.root), [])

    def test_ignore_pattern_skips_workflow(self):
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\njobs:\n  test:\n    steps:\n      - uses: actions/checkout@main\n",
        )
        self.assertEqual(check_workflow_action_refs(self.root, ignore=[".github/workflows/**"]), [])

    def test_run_all_includes_and_disable_skips(self):
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\njobs:\n  test:\n    steps:\n      - uses: actions/checkout@main\n",
        )
        checks = {finding.check for finding in run_all(self.root)}
        self.assertIn("workflow-action-refs", checks)
        checks = {finding.check for finding in run_all(self.root, disabled=["workflow-action-refs"])}
        self.assertNotIn("workflow-action-refs", checks)


class WorkflowJobTimeoutTests(RepoFixture):
    def test_jobs_with_timeout_pass(self):
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\njobs:\n  test:\n    runs-on: ubuntu-latest\n    timeout-minutes: 15\n    steps:\n      - run: echo ok\n"
            "  build:\n    runs-on: ubuntu-latest\n    timeout-minutes: 30\n    steps:\n      - run: echo ok\n",
        )
        self.assertEqual(check_workflow_job_timeout(self.root), [])

    def test_missing_timeout_reported_with_line(self):
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\npermissions:\n  contents: read\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n",
        )
        findings = check_workflow_job_timeout(self.root)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].check, "workflow-job-timeout")
        self.assertEqual(findings[0].severity, "warning")
        self.assertEqual(findings[0].path, ".github/workflows/ci.yml")
        self.assertEqual(findings[0].line, 5)
        self.assertIn("job test has no timeout-minutes", findings[0].message)

    def test_only_jobs_missing_timeout_reported(self):
        write(
            self.root,
            ".github/workflows/ci.yaml",
            "name: ci\njobs:\n  test:\n    runs-on: ubuntu-latest\n    timeout-minutes: 15\n  build:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n",
        )
        findings = check_workflow_job_timeout(self.root)
        self.assertEqual([(f.line, f.message.split(" ")[1]) for f in findings], [(6, "build")])

    def test_quoted_timeout_value_passes(self):
        write(
            self.root,
            ".github/workflows/ci.yml",
            'name: ci\njobs:\n  test:\n    runs-on: ubuntu-latest\n    timeout-minutes: "30"\n    steps:\n      - run: echo ok\n',
        )
        self.assertEqual(check_workflow_job_timeout(self.root), [])

    def test_commented_timeout_and_step_input_ignored(self):
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\njobs:\n  test:\n    runs-on: ubuntu-latest\n    # timeout-minutes: 15\n    steps:\n      - uses: some/action@v1\n        with:\n          timeout-minutes: 5\n",
        )
        findings = check_workflow_job_timeout(self.root)
        self.assertEqual(len(findings), 1)
        self.assertIn("job test has no timeout-minutes", findings[0].message)

    def test_top_level_keys_after_jobs_ignored(self):
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\njobs:\n  test:\n    runs-on: ubuntu-latest\n    timeout-minutes: 15\nenv:\n  timeout-minutes: 5\n",
        )
        self.assertEqual(check_workflow_job_timeout(self.root), [])

    def test_ignore_and_disable(self):
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n",
        )
        self.assertEqual(check_workflow_job_timeout(self.root, ignore=[".github/workflows/**"]), [])
        checks = {finding.check for finding in run_all(self.root)}
        self.assertIn("workflow-job-timeout", checks)
        checks = {finding.check for finding in run_all(self.root, disabled=["workflow-job-timeout"])}
        self.assertNotIn("workflow-job-timeout", checks)


class PackageScriptTests(RepoFixture):
    def test_existing_script_files_pass(self):
        write(self.root, "index.js", "export {};\n")
        write(self.root, "scripts/check.mjs", "export {};\n")
        write(
            self.root,
            "package.json",
            json.dumps({"scripts": {"check": "node --check index.js && node scripts/check.mjs"}}),
        )
        self.assertEqual(check_package_scripts(self.root), [])

    def test_missing_script_file_reported(self):
        write(
            self.root,
            "package.json",
            json.dumps({"scripts": {"check": "node scripts/missing.mjs"}}),
        )
        findings = check_package_scripts(self.root)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].check, "package-scripts")
        self.assertEqual(findings[0].severity, "warning")
        self.assertEqual(findings[0].path, "package.json")
        self.assertIn('script "check" references missing file: scripts/missing.mjs', findings[0].message)

    def test_inline_code_module_and_test_runner_commands_skipped(self):
        write(
            self.root,
            "package.json",
            json.dumps({"scripts": {
                "test": "node --test",
                "eval": "node -e \"console.log('hi')\"",
                "unit": "python -m unittest discover -s tests",
                "inline": "python -c \"print(1)\"",
                "run": "npm run check",
            }}),
        )
        self.assertEqual(check_package_scripts(self.root), [])

    def test_python_and_bash_scripts_checked(self):
        write(self.root, "scripts/ok.py", "print('ok')\n")
        write(
            self.root,
            "package.json",
            json.dumps({"scripts": {"lint": "python scripts/ok.py; bash scripts/missing.sh"}}),
        )
        findings = check_package_scripts(self.root)
        self.assertEqual(len(findings), 1)
        self.assertIn("missing file: scripts/missing.sh", findings[0].message)

    def test_missing_or_invalid_package_json_skipped(self):
        self.assertEqual(check_package_scripts(self.root), [])
        write(self.root, "package.json", "{not json")
        self.assertEqual(check_package_scripts(self.root), [])
        write(self.root, "package.json", json.dumps({"name": "x"}))
        self.assertEqual(check_package_scripts(self.root), [])
        write(self.root, "package.json", json.dumps({"scripts": {"check": 42}}))
        self.assertEqual(check_package_scripts(self.root), [])

    def test_option_arguments_before_script_are_skipped(self):
        write(self.root, "scripts/run.mjs", "export {};\n")
        write(
            self.root,
            "package.json",
            json.dumps({"scripts": {"start": "node --require dotenv/config scripts/run.mjs"}}),
        )
        self.assertEqual(check_package_scripts(self.root), [])

    def test_run_all_includes_and_disable_skips(self):
        write(
            self.root,
            "package.json",
            json.dumps({"scripts": {"check": "node scripts/missing.mjs"}}),
        )
        checks = {finding.check for finding in run_all(self.root)}
        self.assertIn("package-scripts", checks)
        checks = {finding.check for finding in run_all(self.root, disabled=["package-scripts"])}
        self.assertNotIn("package-scripts", checks)


class DocsIndexTests(RepoFixture):
    def test_docs_mentioned_by_path_or_name_pass(self):
        write(self.root, "README.md", GOOD_README + "\n见 docs/setup.md 与 guide.md\n")
        write(self.root, "docs/setup.md", "# setup\n")
        write(self.root, "docs/guide.md", "# guide\n")
        self.assertEqual(check_docs_index(self.root), [])

    def test_unmentioned_doc_reported(self):
        write(self.root, "README.md", GOOD_README)
        write(self.root, "docs/missing.md", "# missing\n")
        findings = check_docs_index(self.root)
        self.assertEqual(len(findings), 1)
        finding = findings[0]
        self.assertEqual(finding.check, "docs-index")
        self.assertEqual(finding.severity, "warning")
        self.assertEqual(finding.path, "docs/missing.md")
        self.assertEqual(finding.message, "docs file is not mentioned in README.md")

    def test_name_mention_counts_as_covered(self):
        write(self.root, "README.md", GOOD_README + "\nmissing.md\n")
        write(self.root, "docs/missing.md", "# missing\n")
        self.assertEqual(check_docs_index(self.root), [])

    def test_nested_docs_checked(self):
        write(self.root, "README.md", GOOD_README)
        write(self.root, "docs/sub/deep.md", "# deep\n")
        findings = check_docs_index(self.root)
        self.assertEqual([finding.path for finding in findings], ["docs/sub/deep.md"])

    def test_missing_docs_dir_or_readme_skipped(self):
        self.assertEqual(check_docs_index(self.root), [])
        write(self.root, "docs/missing.md", "# missing\n")
        self.assertEqual(check_docs_index(self.root), [])
        write(self.root, "README.md", GOOD_README)
        write(self.root, "docs/image.png", "binary")
        findings = check_docs_index(self.root)
        self.assertEqual([finding.path for finding in findings], ["docs/missing.md"])

    def test_ignore_skips_docs(self):
        write(self.root, "README.md", GOOD_README)
        write(self.root, "docs/generated/page.md", "# page\n")
        self.assertEqual(check_docs_index(self.root, ignore=("docs/generated/**",)), [])
        findings = check_docs_index(self.root)
        self.assertEqual([finding.path for finding in findings], ["docs/generated/page.md"])

    def test_disable_and_run_all(self):
        write(self.root, "README.md", GOOD_README)
        write(self.root, "docs/missing.md", "# missing\n")
        checks = {finding.check for finding in run_all(self.root)}
        self.assertIn("docs-index", checks)
        checks = {finding.check for finding in run_all(self.root, disabled=["docs-index"])}
        self.assertNotIn("docs-index", checks)


class PackageFieldTests(RepoFixture):
    def test_complete_package_passes(self):
        write(
            self.root,
            "package.json",
            json.dumps({
                "name": "demo",
                "version": "1.0.0",
                "description": "demo package",
                "license": "MIT",
                "scripts": {"test": "node --test"},
            }),
        )
        self.assertEqual(check_package_fields(self.root), [])

    def test_missing_name_and_version_reported_as_errors(self):
        write(self.root, "package.json", json.dumps({"description": "demo", "license": "MIT", "scripts": {"test": "node --test"}}))
        findings = check_package_fields(self.root)
        self.assertEqual(len(findings), 2)
        for finding in findings:
            self.assertEqual(finding.check, "package-fields")
            self.assertEqual(finding.severity, "error")
            self.assertEqual(finding.path, "package.json")
        messages = [finding.message for finding in findings]
        self.assertIn("missing or empty name", messages)
        self.assertIn("missing or empty version", messages)

    def test_missing_description_license_scripts_reported_as_warnings(self):
        write(self.root, "package.json", json.dumps({"name": "demo", "version": "1.0.0"}))
        findings = check_package_fields(self.root)
        self.assertEqual(len(findings), 3)
        for finding in findings:
            self.assertEqual(finding.severity, "warning")
        messages = [finding.message for finding in findings]
        self.assertIn("missing description", messages)
        self.assertIn("missing license", messages)
        self.assertIn("missing or empty scripts", messages)

    def test_blank_fields_reported(self):
        write(
            self.root,
            "package.json",
            json.dumps({"name": " ", "version": "", "description": "", "license": "", "scripts": {}}),
        )
        findings = check_package_fields(self.root)
        self.assertEqual(len(findings), 5)
        severities = sorted(finding.severity for finding in findings)
        self.assertEqual(severities, ["error", "error", "warning", "warning", "warning"])

    def test_missing_or_invalid_package_skipped(self):
        self.assertEqual(check_package_fields(self.root), [])
        write(self.root, "package.json", "{not json")
        self.assertEqual(check_package_fields(self.root), [])
        write(self.root, "package.json", "[]")
        self.assertEqual(check_package_fields(self.root), [])

    def test_disable_and_run_all(self):
        write(self.root, "package.json", json.dumps({"name": "demo"}))
        checks = {finding.check for finding in run_all(self.root)}
        self.assertIn("package-fields", checks)
        checks = {finding.check for finding in run_all(self.root, disabled=["package-fields"])}
        self.assertNotIn("package-fields", checks)


class WorkflowDeprecatedCommandTests(RepoFixture):
    def test_clean_workflow_passes(self):
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\npermissions:\n  contents: read\njobs:\n  test:\n    steps:\n      - run: echo \"ok\" >> $GITHUB_OUTPUT\n",
        )
        self.assertEqual(check_workflow_deprecated_commands(self.root), [])

    def test_set_output_reported_with_line(self):
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\njobs:\n  test:\n    steps:\n      - run: echo \"::set-output name=version::1.0\"\n",
        )
        findings = check_workflow_deprecated_commands(self.root)
        self.assertEqual(len(findings), 1)
        finding = findings[0]
        self.assertEqual(finding.check, "workflow-deprecated-commands")
        self.assertEqual(finding.severity, "warning")
        self.assertEqual(finding.path, ".github/workflows/ci.yml")
        self.assertEqual(finding.line, 5)
        self.assertIn("::set-output", finding.message)

    def test_save_state_set_env_and_add_path_reported(self):
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\njobs:\n  test:\n    steps:\n"
            "      - run: echo \"::save-state name=x::y\"\n"
            "      - run: echo \"::set-env name=A::B\"\n"
            "      - run: echo \"::add-path::/tmp/bin\"\n",
        )
        findings = check_workflow_deprecated_commands(self.root)
        self.assertEqual([finding.line for finding in findings], [5, 6, 7])
        messages = " ".join(finding.message for finding in findings)
        for name in ("::save-state", "::set-env", "::add-path"):
            self.assertIn(name, messages)

    def test_comment_line_skipped(self):
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\n# echo \"::set-output name=x::y\"\njobs: {}\n",
        )
        self.assertEqual(check_workflow_deprecated_commands(self.root), [])

    def test_ignore_skips_workflow(self):
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\njobs:\n  test:\n    steps:\n      - run: echo \"::set-output name=x::y\"\n",
        )
        self.assertEqual(check_workflow_deprecated_commands(self.root, ignore=(".github/workflows/ci.yml",)), [])

    def test_disable_and_run_all(self):
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\njobs:\n  test:\n    steps:\n      - run: echo \"::set-output name=x::y\"\n",
        )
        checks = {finding.check for finding in run_all(self.root)}
        self.assertIn("workflow-deprecated-commands", checks)
        checks = {finding.check for finding in run_all(self.root, disabled=["workflow-deprecated-commands"])}
        self.assertNotIn("workflow-deprecated-commands", checks)


class WorkflowPullRequestTargetTests(RepoFixture):
    def test_pull_request_trigger_passes(self):
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\non:\n  pull_request:\n  push:\n    branches: [main]\npermissions:\n  contents: read\n",
        )
        self.assertEqual(check_workflow_pull_request_target(self.root), [])

    def test_pull_request_target_reported_with_line(self):
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\non:\n  pull_request_target:\n    types: [opened]\npermissions:\n  contents: read\n",
        )
        findings = check_workflow_pull_request_target(self.root)
        self.assertEqual(len(findings), 1)
        finding = findings[0]
        self.assertEqual(finding.check, "workflow-pull-request-target")
        self.assertEqual(finding.severity, "warning")
        self.assertEqual(finding.path, ".github/workflows/ci.yml")
        self.assertEqual(finding.line, 3)
        self.assertIn("pull_request_target", finding.message)

    def test_comment_line_skipped(self):
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\n# on:\n#   pull_request_target:\non:\n  push:\n",
        )
        self.assertEqual(check_workflow_pull_request_target(self.root), [])

    def test_pull_request_prefix_does_not_match(self):
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\non:\n  pull_request_review:\n  pull_request_review_comment:\n",
        )
        self.assertEqual(check_workflow_pull_request_target(self.root), [])

    def test_ignore_skips_workflow(self):
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\non:\n  pull_request_target:\n",
        )
        self.assertEqual(check_workflow_pull_request_target(self.root, ignore=(".github/workflows/ci.yml",)), [])

    def test_disable_and_run_all(self):
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\non:\n  pull_request_target:\n",
        )
        checks = {finding.check for finding in run_all(self.root)}
        self.assertIn("workflow-pull-request-target", checks)
        checks = {finding.check for finding in run_all(self.root, disabled=["workflow-pull-request-target"])}
        self.assertNotIn("workflow-pull-request-target", checks)


class WorkflowPathTests(RepoFixture):
    def test_matching_paths_pass(self):
        write(self.root, "simulator/model.py", "x = 1\n")
        write(self.root, "README.md", "# Demo\n")
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\non:\n  push:\n    paths:\n      - 'simulator/**'\n      - '**/*.md'\n",
        )
        self.assertEqual(check_workflow_paths(self.root), [])

    def test_unmatched_path_reported_with_line(self):
        write(self.root, "README.md", "# Demo\n")
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\non:\n  push:\n    paths:\n      - 'missing/**'\n",
        )
        findings = check_workflow_paths(self.root)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].check, "workflow-paths")
        self.assertEqual(findings[0].severity, "warning")
        self.assertEqual(findings[0].path, ".github/workflows/ci.yml")
        self.assertEqual(findings[0].line, 5)
        self.assertIn("paths filter pattern matches no files: missing/**", findings[0].message)

    def test_paths_ignore_unmatched_reported(self):
        write(self.root, "README.md", "# Demo\n")
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\non:\n  push:\n    paths-ignore:\n      - 'generated/**'\n",
        )
        findings = check_workflow_paths(self.root)
        self.assertEqual(len(findings), 1)
        self.assertIn("generated/**", findings[0].message)

    def test_inline_paths_value_skipped(self):
        write(self.root, "README.md", "# Demo\n")
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\non:\n  push:\n    paths: [docs/**]\n",
        )
        self.assertEqual(check_workflow_paths(self.root), [])

    def test_quoted_patterns_and_comments(self):
        write(self.root, "docs/guide.md", "# Guide\n")
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\non:\n  push:\n    paths:\n      - \"docs/**\"  # docs only\n      # - 'never/**'\n",
        )
        self.assertEqual(check_workflow_paths(self.root), [])

    def test_paths_block_ends_at_next_key(self):
        write(self.root, "docs/guide.md", "# Guide\n")
        write(
            self.root,
            ".github/workflows/ci.yml",
            "name: ci\non:\n  push:\n    paths:\n      - 'docs/**'\n  pull_request:\n    paths:\n      - 'tests/**'\n",
        )
        findings = check_workflow_paths(self.root)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].line, 8)
        self.assertIn("tests/**", findings[0].message)

    def test_ignore_and_disable(self):
        write(self.root, ".github/workflows/ci.yml", "name: ci\non:\n  push:\n    paths:\n      - 'missing/**'\n")
        self.assertEqual(check_workflow_paths(self.root, ignore=[".github/workflows/**"]), [])
        checks = {finding.check for finding in run_all(self.root)}
        self.assertIn("workflow-paths", checks)
        checks = {finding.check for finding in run_all(self.root, disabled=["workflow-paths"])}
        self.assertNotIn("workflow-paths", checks)


class ReportTests(RepoFixture):
    def test_summarize_counts(self):
        findings = [
            Finding("a", "error", "x", "m1"),
            Finding("b", "warning", "y", "m2"),
            Finding("c", "warning", "z", "m3"),
            Finding("d", "info", ".", "m4"),
        ]
        self.assertEqual(summarize(findings), {"error": 1, "warning": 2, "info": 1, "total": 4})

    def test_format_report_lists_findings(self):
        findings = [Finding("local-links", "error", "README.md", "broken local link: docs/x.md", line=3)]
        report = format_report(findings, self.root)
        self.assertIn("1 error(s), 0 warning(s)", report)
        self.assertIn("[error] local-links README.md:3: broken local link: docs/x.md", report)

    def test_format_report_empty(self):
        report = format_report([], self.root)
        self.assertIn("no findings", report)

    def test_format_github_error_with_line(self):
        findings = [Finding("local-links", "error", "README.md", "broken local link: docs/x.md", line=12)]
        self.assertEqual(
            format_github(findings, self.root),
            "::error file=README.md,line=12::broken local link: docs/x.md",
        )

    def test_format_github_maps_severities(self):
        findings = [
            Finding("large-files", "warning", "big.bin", "file is 2000 bytes (limit 1000)"),
            Finding("required-files", "info", ".", "missing CONTRIBUTING guide"),
        ]
        self.assertEqual(
            format_github(findings, self.root).splitlines(),
            [
                "::warning file=big.bin::file is 2000 bytes (limit 1000)",
                "::notice::missing CONTRIBUTING guide",
            ],
        )

    def test_format_github_escapes_message(self):
        findings = [Finding("secrets", "error", "a.txt", "50% done\nnext", line=3)]
        self.assertEqual(
            format_github(findings, self.root),
            "::error file=a.txt,line=3::50%25 done%0Anext",
        )

    def test_format_github_empty(self):
        self.assertEqual(format_github([], self.root), "")

    def test_format_sarif_structure(self):
        findings = [
            Finding("local-links", "error", "README.md", "broken local link: docs/x.md", line=12),
            Finding("large-files", "warning", "big.bin", "file is 2000 bytes (limit 1000)"),
            Finding("required-files", "info", ".", "missing CONTRIBUTING guide"),
        ]
        payload = json.loads(format_sarif([(self.root, findings)]))
        self.assertEqual(payload["version"], "2.1.0")
        self.assertEqual(payload["$schema"], "https://json.schemastore.org/sarif-2.1.0.json")
        self.assertEqual(len(payload["runs"]), 1)
        run = payload["runs"][0]
        self.assertEqual(run["tool"]["driver"]["name"], "repo-doctor")
        rule_ids = [rule["id"] for rule in run["tool"]["driver"]["rules"]]
        self.assertEqual(rule_ids, ["local-links", "large-files", "required-files"])
        results = run["results"]
        self.assertEqual(results[0]["level"], "error")
        self.assertEqual(results[0]["locations"][0]["physicalLocation"]["region"]["startLine"], 12)
        self.assertEqual(results[1]["level"], "warning")
        self.assertNotIn("locations", results[2])
        self.assertEqual(results[2]["level"], "note")

    def test_format_sarif_multiple_reports(self):
        payload = json.loads(format_sarif([(self.root, []), (self.root, [Finding("secrets", "error", "a.txt", "x")])]))
        self.assertEqual(len(payload["runs"]), 2)
        self.assertEqual(payload["runs"][1]["results"][0]["ruleId"], "secrets")

    def test_format_junit_structure(self):
        findings = [
            Finding("local-links", "error", "README.md", "broken local link: docs/x.md", line=12),
            Finding("large-files", "warning", "big.bin", "file is 2000 bytes (limit 1000)"),
        ]
        payload = ElementTree.fromstring(format_junit([(self.root, findings)]))
        self.assertEqual(payload.tag, "testsuites")
        self.assertEqual(payload.get("tests"), "2")
        self.assertEqual(payload.get("failures"), "2")
        suite = payload.find("testsuite")
        self.assertTrue(suite.get("name").startswith("repo-doctor: "))
        self.assertEqual(suite.get("tests"), "2")
        cases = suite.findall("testcase")
        self.assertEqual(cases[0].get("classname"), "repo-doctor.local-links")
        self.assertEqual(cases[0].get("name"), "README.md:12")
        self.assertEqual(cases[0].find("failure").get("type"), "error")
        self.assertEqual(cases[1].find("failure").get("type"), "warning")

    def test_format_junit_healthy_report_passes(self):
        payload = ElementTree.fromstring(format_junit([(self.root, [])]))
        self.assertEqual(payload.get("tests"), "1")
        self.assertEqual(payload.get("failures"), "0")
        suite = payload.find("testsuite")
        self.assertEqual(suite.get("tests"), "1")
        self.assertEqual(suite.get("failures"), "0")
        case = suite.find("testcase")
        self.assertEqual(case.get("name"), "no findings")
        self.assertIsNone(case.find("failure"))

    def test_format_junit_escapes_xml(self):
        findings = [Finding("secrets", "error", "a&b.txt", 'bad <tag> & "quote"', line=3)]
        payload = ElementTree.fromstring(format_junit([(self.root, findings)]))
        failure = payload.find("testsuite/testcase/failure")
        self.assertEqual(failure.get("message"), 'bad <tag> & "quote"')
        self.assertIn("[error] secrets a&b.txt:3:", failure.text)

    def test_format_junit_multiple_reports(self):
        payload = ElementTree.fromstring(
            format_junit([(self.root, []), (self.root, [Finding("secrets", "error", "a.txt", "x")])])
        )
        self.assertEqual(len(payload.findall("testsuite")), 2)
        self.assertEqual(payload.get("tests"), "2")
        self.assertEqual(payload.get("failures"), "1")

    def test_workflow_with_permissions_passes(self):
        write(self.root, ".github/workflows/ci.yml", "name: ci\npermissions:\n  contents: read\njobs: {}\n")
        self.assertEqual(check_workflow_permissions(self.root), [])

    def test_workflow_without_permissions_reported(self):
        write(self.root, ".github/workflows/ci.yml", "name: ci\njobs:\n  test:\n    runs-on: ubuntu-latest\n")
        findings = check_workflow_permissions(self.root)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].check, "workflow-permissions")
        self.assertEqual(findings[0].severity, "warning")
        self.assertEqual(findings[0].path, ".github/workflows/ci.yml")
        self.assertIn("does not declare permissions", findings[0].message)

    def test_commented_permissions_do_not_count(self):
        write(self.root, ".github/workflows/ci.yaml", "name: ci\n# permissions: write-all\njobs: {}\n")
        findings = check_workflow_permissions(self.root)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].path, ".github/workflows/ci.yaml")

    def test_ignore_pattern_skips_workflow(self):
        write(self.root, ".github/workflows/ci.yml", "name: ci\njobs: {}\n")
        self.assertEqual(check_workflow_permissions(self.root, ignore=[".github/workflows/**"]), [])

    def test_run_all_includes_and_disable_skips(self):
        write(self.root, ".github/workflows/ci.yml", "name: ci\njobs: {}\n")
        checks = {finding.check for finding in run_all(self.root)}
        self.assertIn("workflow-permissions", checks)
        checks = {finding.check for finding in run_all(self.root, disabled=["workflow-permissions"])}
        self.assertNotIn("workflow-permissions", checks)

    def test_baseline_payload_sorts_and_dedupes(self):
        findings = [
            Finding("secrets", "error", "b.txt", "x"),
            Finding("local-links", "error", "README.md", "broken local link: missing.md", line=3),
            Finding("secrets", "error", "b.txt", "x"),
        ]
        payload = baseline_payload(findings)
        self.assertEqual(payload["version"], 1)
        self.assertEqual(
            payload["findings"],
            [
                {"check": "local-links", "path": "README.md", "message": "broken local link: missing.md"},
                {"check": "secrets", "path": "b.txt", "message": "x"},
            ],
        )

    def test_load_baseline_roundtrip(self):
        findings = [Finding("secrets", "error", "b.txt", "x")]
        keys = load_baseline(json.dumps(baseline_payload(findings)))
        self.assertEqual(keys, {("secrets", "b.txt", "x")})
        self.assertEqual(filter_new_findings(findings, keys), [])

    def test_load_baseline_rejects_invalid_json(self):
        with self.assertRaises(ValueError):
            load_baseline("{not json")

    def test_load_baseline_rejects_wrong_version(self):
        with self.assertRaises(ValueError):
            load_baseline(json.dumps({"version": 2, "findings": []}))

    def test_load_baseline_rejects_bad_entry(self):
        with self.assertRaises(ValueError):
            load_baseline(json.dumps({"version": 1, "findings": [{"check": "secrets"}]}))

    def test_filter_new_findings_keeps_new_ones(self):
        known = Finding("secrets", "error", "b.txt", "x")
        new = Finding("secrets", "error", "c.txt", "y")
        keys = load_baseline(json.dumps(baseline_payload([known])))
        self.assertEqual(filter_new_findings([known, new], keys), [new])

    def test_finding_to_dict_includes_line(self):
        finding = Finding("secrets", "error", "a.txt", "possible github-token committed", line=7)
        self.assertEqual(finding.to_dict()["line"], 7)
        self.assertNotIn("line", Finding("secrets", "error", "a.txt", "x").to_dict())

    def test_run_all_collects_everything(self):
        write(self.root, "README.md", "# demo\n\n[bad](missing.md)\n")
        findings = run_all(self.root)
        checks = {finding.check for finding in findings}
        self.assertIn("required-files", checks)
        self.assertIn("readme-sections", checks)
        self.assertIn("local-links", checks)


if __name__ == "__main__":
    unittest.main()
