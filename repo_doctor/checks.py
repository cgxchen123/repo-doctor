"""Repository health checks for README, README title, README image alt text, docs index, licenses, license mismatches, community files, links, Markdown code fences, tables and heading levels, secrets, merge conflicts, stale counts, workflow permissions, workflow action refs, workflow job timeouts, workflow paths filters, deprecated workflow commands, pull_request_target triggers, package.json fields and script files, and large files."""

from __future__ import annotations

import fnmatch
import glob
import json
import os
import re
from dataclasses import dataclass
from html import escape
from pathlib import Path

from . import __version__

SKIP_DIRS = {
    ".git",
    ".hg",
    ".svn",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    "dist",
    "build",
    ".mypy_cache",
    ".pytest_cache",
    ".gradle",
    ".pio",
    "target",
    ".tox",
    ".eggs",
    ".next",
    ".cache",
}
TEXT_SUFFIXES = {
    ".md",
    ".txt",
    ".py",
    ".toml",
    ".yml",
    ".yaml",
    ".json",
    ".cfg",
    ".ini",
    ".sh",
    ".js",
    ".mjs",
    ".ts",
    ".env",
}
README_NAMES = ("README.md", "README.rst", "README.txt", "README")
LICENSE_NAMES = ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING", "COPYING.md")
CI_FILES = (".gitlab-ci.yml", "azure-pipelines.yml", ".circleci/config.yml")
CONTRIBUTING_NAMES = ("CONTRIBUTING.md", "CONTRIBUTING.rst", "docs/CONTRIBUTING.md")

SECRET_PATTERNS = (
    ("aws-access-key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("github-token", re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}")),
    ("github-fine-grained-token", re.compile(r"github_pat_[A-Za-z0-9_]{20,}")),
    ("gitlab-token", re.compile(r"glpat-[A-Za-z0-9_-]{20,}")),
    ("npm-token", re.compile(r"npm_[A-Za-z0-9]{36}")),
    ("slack-token", re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}")),
    ("slack-webhook", re.compile(r"https://hooks\.slack\.com/services/T[A-Z0-9]{8,}/B[A-Z0-9]{8,}/[A-Za-z0-9]{20,}")),
    ("discord-webhook", re.compile(r"https://discord(?:app)?\.com/api/webhooks/[0-9]{10,}/[A-Za-z0-9_-]{20,}")),
    ("google-api-key", re.compile(r"AIza[0-9A-Za-z_-]{35}")),
    ("stripe-secret-key", re.compile(r"(?:sk|rk)_live_[0-9A-Za-z]{20,}")),
    ("anthropic-api-key", re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}")),
    ("openai-api-key", re.compile(r"sk-proj-[A-Za-z0-9_-]{20,}")),
    ("pypi-token", re.compile(r"pypi-[A-Za-z0-9_-]{20,}")),
    ("huggingface-token", re.compile(r"hf_[A-Za-z0-9]{20,}")),
    ("private-key-block", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |ENCRYPTED )?PRIVATE KEY-----")),
)

README_SECTIONS = (
    ("quick start", ("快速开始", "安装", "install", "quick start", "getting started")),
    ("usage", ("用法", "使用", "usage", "how to use")),
    ("license", ("许可证", "许可", "license", "licence")),
    ("contributing", ("贡献", "contributing", "contribution")),
)

SEVERITY_RANK = {"info": 0, "warning": 1, "error": 2}
GITHUB_LEVELS = {"error": "error", "warning": "warning", "info": "notice"}
SARIF_SCHEMA = "https://json.schemastore.org/sarif-2.1.0.json"
SARIF_LEVELS = {"error": "error", "warning": "warning", "info": "note"}

CHECK_DESCRIPTIONS = {
    "required-files": "README, LICENSE, .gitignore, CI configuration and CONTRIBUTING presence",
    "gitignore-content": ".gitignore content: empty or comments only",
    "license-content": "license file content: empty or unrecognized license statement",
    "license-mismatch": "package.json license field that does not match the LICENSE file",
    "community-files": "security policy, issue templates and dependabot configuration presence",
    "readme-sections": "README sections: quick start, usage, license, contributing",
    "readme-title": "README starts with an H1 title",
    "readme-image-alt": "README images include alt text",
    "docs-index": "docs Markdown files that are not mentioned in README.md",
    "local-links": "broken local Markdown links (inline links and reference definitions)",
    "markdown-fences": "unclosed Markdown code fences",
    "markdown-tables": "Markdown table header and separator column counts match",
    "markdown-headings": "Markdown heading levels that skip a level",
    "secrets": "possible AWS/Google/Stripe/Anthropic/OpenAI keys, GitHub/GitLab/npm/PyPI/Hugging Face/Slack tokens, Slack/Discord webhooks and private key blocks",
    "merge-conflicts": "unresolved Git merge conflict markers (<<<<<<<, |||||||, >>>>>>>)",
    "stale-counts": "documented file counts that no longer match the glob they describe",
    "workflow-permissions": "GitHub Actions workflows that do not declare permissions",
    "workflow-action-refs": "GitHub Actions uses: references that point at a moving branch instead of a tag or SHA",
    "workflow-job-timeout": "GitHub Actions jobs that do not set timeout-minutes",
    "workflow-paths": "GitHub Actions paths filters that match no files in the repository",
    "workflow-deprecated-commands": "GitHub Actions workflow commands ::set-output, ::save-state, ::set-env and ::add-path",
    "workflow-pull-request-target": "GitHub Actions workflows triggered by pull_request_target",
    "package-fields": "package.json name, version, description, license and scripts fields",
    "package-scripts": "package.json scripts that reference missing local script files",
    "large-files": "files larger than the configured size limit",
}

CONFLICT_MARKERS = ("<<<<<<< ", "||||||| ", ">>>>>>> ")
LICENSE_KEYWORDS = (
    "mit license",
    "apache license",
    "gnu general public license",
    "gnu lesser general public license",
    "gnu affero general public license",
    "bsd",
    "mozilla public license",
    "isc license",
    "the unlicense",
    "creative commons",
    "all rights reserved",
)
COUNT_MARKER_RE = re.compile(r"<!--\s*repo-doctor:count\s+(\d+)\s+((?:\"[^\"]+\"\s*)+)-->")
COUNT_GLOB_RE = re.compile(r"\"([^\"]+)\"")

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
IMAGE_RE = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")
HTML_IMG_RE = re.compile(r"<img\b[^>]*>", re.IGNORECASE)
HTML_ALT_RE = re.compile(r"(?<![-\w])alt\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>]+))", re.IGNORECASE)
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
LINK_DEF_RE = re.compile(r"^\s{0,3}\[([^\]]+)\]:\s*(\S+)")
HTML_LINK_RE = re.compile(
    r"<(?:a|img|source|video|audio|iframe)\b[^>]*?\b(?:href|src)\s*=\s*[\"']([^\"']+)[\"']",
    re.IGNORECASE,
)
FENCE_RE = re.compile(r"^(```+|~~~+)")
FENCE_LINE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
TABLE_SEPARATOR_RE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$")
TABLE_CELL_SPLIT_RE = re.compile(r"(?<!\\)\|")


def _iter_non_fence_lines(text: str):
    in_fence = False
    fence_char = ""
    fence_len = 0
    for lineno, line in enumerate(text.splitlines(), 1):
        match = FENCE_RE.match(line.lstrip())
        if not in_fence:
            if match:
                in_fence = True
                fence_char = match.group(1)[0]
                fence_len = len(match.group(1))
                continue
            yield lineno, line
        elif match and match.group(1)[0] == fence_char and len(match.group(1)) >= fence_len:
            in_fence = False


def _strip_inline_code(line: str) -> str:
    result = []
    i = 0
    n = len(line)
    while i < n:
        if line[i] != "`":
            result.append(line[i])
            i += 1
            continue
        j = i
        while j < n and line[j] == "`":
            j += 1
        tick_len = j - i
        k = j
        closing_end = -1
        while k < n:
            if line[k] == "`":
                m = k
                while m < n and line[m] == "`":
                    m += 1
                if m - k == tick_len:
                    closing_end = m
                    break
                k = m
            else:
                k += 1
        if closing_end == -1:
            result.append(line[i:j])
            i = j
        else:
            i = closing_end
    return "".join(result)


@dataclass(frozen=True)
class Finding:
    check: str
    severity: str
    path: str
    message: str
    line: int | None = None

    def to_dict(self) -> dict:
        data = {"check": self.check, "severity": self.severity, "path": self.path, "message": self.message}
        if self.line is not None:
            data["line"] = self.line
        return data


def _matches_ignore(rel: str, patterns) -> bool:
    for pattern in patterns:
        pattern = pattern.strip()
        if pattern.startswith("./"):
            pattern = pattern[2:]
        pattern = pattern.rstrip("/")
        if not pattern:
            continue
        if pattern.endswith("/**"):
            prefix = pattern[:-3].rstrip("/")
            if rel == prefix or rel.startswith(prefix + "/"):
                return True
            continue
        if fnmatch.fnmatch(rel, pattern) or fnmatch.fnmatch(rel, pattern + "/*"):
            return True
    return False


def _walk_files(root: Path, ignore=()):
    patterns = tuple(ignore)
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(name for name in dirnames if name not in SKIP_DIRS)
        for name in sorted(filenames):
            path = Path(dirpath) / name
            if patterns and _matches_ignore(_rel(root, path), patterns):
                continue
            yield path


def _rel(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def _first_existing(root: Path, names) -> str | None:
    for name in names:
        if (root / name).is_file():
            return name
    return None


def _has_ci(root: Path) -> bool:
    workflows = root / ".github/workflows"
    if workflows.is_dir():
        for path in workflows.iterdir():
            if path.is_file() and path.suffix.lower() in (".yml", ".yaml"):
                return True
    return any((root / name).is_file() for name in CI_FILES)


def check_required_files(root: Path) -> list[Finding]:
    findings: list[Finding] = []
    if _first_existing(root, README_NAMES) is None:
        findings.append(Finding("required-files", "error", ".", "missing README file"))
    if _first_existing(root, LICENSE_NAMES) is None:
        findings.append(Finding("required-files", "error", ".", "missing LICENSE file"))
    if not (root / ".gitignore").is_file():
        findings.append(Finding("required-files", "warning", ".", "missing .gitignore"))
    if not _has_ci(root):
        findings.append(Finding("required-files", "warning", ".", "no CI configuration found"))
    if not any((root / name).is_file() for name in CONTRIBUTING_NAMES):
        findings.append(Finding("required-files", "info", ".", "missing CONTRIBUTING guide"))
    return findings


def check_gitignore_content(root: Path) -> list[Finding]:
    path = root / ".gitignore"
    if not path.is_file():
        return []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    patterns = [
        line.strip()
        for line in text.splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    if not patterns:
        return [Finding("gitignore-content", "warning", ".gitignore", ".gitignore has no patterns")]
    return []


def check_license_content(root: Path) -> list[Finding]:
    name = _first_existing(root, LICENSE_NAMES)
    if name is None:
        return []
    try:
        text = (root / name).read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return []
    lowered = text.lower()
    if not lowered.strip():
        return [Finding("license-content", "warning", name, "license file is empty")]
    if not any(keyword in lowered for keyword in LICENSE_KEYWORDS):
        return [Finding("license-content", "warning", name, "license file has no recognizable license statement")]
    return []


SPDX_LICENSE_KEYWORDS = {
    "MIT": "mit license",
    "Apache-2.0": "apache license",
    "GPL-2.0": "gnu general public license",
    "GPL-2.0-only": "gnu general public license",
    "GPL-2.0-or-later": "gnu general public license",
    "GPL-3.0": "gnu general public license",
    "GPL-3.0-only": "gnu general public license",
    "GPL-3.0-or-later": "gnu general public license",
    "LGPL-2.1": "gnu lesser general public license",
    "LGPL-2.1-only": "gnu lesser general public license",
    "LGPL-2.1-or-later": "gnu lesser general public license",
    "LGPL-3.0": "gnu lesser general public license",
    "LGPL-3.0-only": "gnu lesser general public license",
    "LGPL-3.0-or-later": "gnu lesser general public license",
    "AGPL-3.0": "gnu affero general public license",
    "AGPL-3.0-only": "gnu affero general public license",
    "AGPL-3.0-or-later": "gnu affero general public license",
    "BSD-2-Clause": "bsd",
    "BSD-3-Clause": "bsd",
    "ISC": "isc license",
    "MPL-2.0": "mozilla public license",
    "Unlicense": "the unlicense",
}


def check_license_mismatch(root: Path) -> list[Finding]:
    package_path = root / "package.json"
    name = _first_existing(root, LICENSE_NAMES)
    if name is None or not package_path.is_file():
        return []
    try:
        package = json.loads(package_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return []
    if not isinstance(package, dict):
        return []
    declared = package.get("license")
    if isinstance(declared, dict):
        declared = declared.get("type")
    if not isinstance(declared, str) or not declared.strip():
        return []
    declared = declared.strip()
    keyword = SPDX_LICENSE_KEYWORDS.get(declared)
    if keyword is None:
        return []
    try:
        text = (root / name).read_text(encoding="utf-8", errors="ignore").lower()
    except OSError:
        return []
    if keyword in text:
        return []
    return [
        Finding(
            "license-mismatch",
            "warning",
            name,
            f"package.json license {declared} does not match {name} content",
        )
    ]


def check_community_files(root: Path) -> list[Finding]:
    findings: list[Finding] = []
    if not any((root / name).is_file() for name in ("SECURITY.md", "docs/SECURITY.md")):
        findings.append(Finding("community-files", "info", ".", "missing security policy (SECURITY.md)"))
    issue_dir = root / ".github/ISSUE_TEMPLATE"
    if not issue_dir.is_dir() or not any(issue_dir.iterdir()):
        findings.append(Finding("community-files", "info", ".", "missing issue templates (.github/ISSUE_TEMPLATE)"))
    if not any((root / name).is_file() for name in (".github/dependabot.yml", ".github/dependabot.yaml")):
        findings.append(Finding("community-files", "info", ".", "missing dependabot configuration (.github/dependabot.yml)"))
    return findings


def extract_headings(text: str) -> list[str]:
    headings: list[str] = []
    for _, line in _iter_non_fence_lines(text):
        match = HEADING_RE.match(line)
        if match:
            headings.append(match.group(2).strip().lower())
    return headings


def check_readme_sections(root: Path) -> list[Finding]:
    readme = _first_existing(root, README_NAMES)
    if readme is None or not readme.lower().endswith(".md"):
        return []
    text = (root / readme).read_text(encoding="utf-8", errors="replace")
    headings = extract_headings(text)
    findings: list[Finding] = []
    for name, keywords in README_SECTIONS:
        if not any(any(keyword in heading for keyword in keywords) for heading in headings):
            findings.append(Finding("readme-sections", "warning", readme, f"README has no section matching: {name}"))
    return findings


def check_readme_title(root: Path) -> list[Finding]:
    readme = _first_existing(root, README_NAMES)
    if readme is None or not readme.lower().endswith(".md"):
        return []
    text = (root / readme).read_text(encoding="utf-8", errors="replace")
    first = next((line.strip() for _, line in _iter_non_fence_lines(text) if line.strip()), "")
    match = HEADING_RE.match(first)
    if match is None or len(match.group(1)) != 1:
        return [Finding("readme-title", "warning", readme, "README does not start with an H1 title")]
    return []


def check_readme_image_alt(root: Path) -> list[Finding]:
    readme = _first_existing(root, README_NAMES)
    if readme is None or not readme.lower().endswith(".md"):
        return []
    text = (root / readme).read_text(encoding="utf-8", errors="replace")
    findings: list[Finding] = []
    for lineno, raw_line in _iter_non_fence_lines(text):
        line = _strip_inline_code(raw_line)
        for match in IMAGE_RE.finditer(line):
            if match.group(1).strip():
                continue
            parts = match.group(2).strip().split()
            target = parts[0] if parts else ""
            findings.append(Finding("readme-image-alt", "warning", readme, f"image has no alt text: {target}", line=lineno))
        for tag in HTML_IMG_RE.findall(line):
            alt = HTML_ALT_RE.search(tag)
            value = next((group for group in alt.groups() if group is not None), "") if alt else ""
            if not value.strip():
                findings.append(Finding("readme-image-alt", "warning", readme, "HTML <img> has no alt text", line=lineno))
    return findings


def _local_target(raw_target: str) -> str | None:
    target = raw_target.strip()
    if target.startswith("<") and ">" in target:
        target = target[1 : target.index(">")]
    else:
        target = target.split()[0] if target else ""
    if not target or target.startswith(
        ("http://", "https://", "mailto:", "tel:", "data:", "javascript:", "#", "//")
    ):
        return None
    target = target.split("#", 1)[0]
    return target or None


def check_docs_index(root: Path, ignore=()) -> list[Finding]:
    docs_dir = root / "docs"
    readme_path = root / "README.md"
    if not docs_dir.is_dir() or not readme_path.is_file():
        return []
    try:
        readme = readme_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    patterns = tuple(ignore)
    findings: list[Finding] = []
    for path in sorted(docs_dir.rglob("*.md")):
        if not path.is_file():
            continue
        rel = _rel(root, path)
        if patterns and _matches_ignore(rel, patterns):
            continue
        if rel in readme or path.name in readme:
            continue
        findings.append(Finding("docs-index", "warning", rel, "docs file is not mentioned in README.md"))
    return findings


def check_local_links(root: Path, ignore=()) -> list[Finding]:
    findings: list[Finding] = []
    for path in _walk_files(root, ignore):
        if path.suffix.lower() not in (".md", ".markdown"):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for lineno, raw_line in _iter_non_fence_lines(text):
            line = _strip_inline_code(raw_line)
            targets = list(LINK_RE.findall(line))
            targets.extend(HTML_LINK_RE.findall(line))
            definition = LINK_DEF_RE.match(line)
            if definition:
                targets.append(definition.group(2))
            for raw_target in targets:
                target = _local_target(raw_target)
                if not target:
                    continue
                resolved = (path.parent / target).resolve()
                if not resolved.exists():
                    findings.append(Finding("local-links", "error", _rel(root, path), f"broken local link: {target}", line=lineno))
    return findings


def check_markdown_fences(root: Path, ignore=()) -> list[Finding]:
    findings: list[Finding] = []
    for path in _walk_files(root, ignore):
        if path.suffix.lower() not in (".md", ".markdown"):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        fence_char = ""
        fence_len = 0
        fence_start = 0
        for lineno, line in enumerate(text.splitlines(), 1):
            match = FENCE_LINE_RE.match(line)
            if not fence_char:
                if match:
                    fence_char = match.group(1)[0]
                    fence_len = len(match.group(1))
                    fence_start = lineno
                continue
            if (
                match
                and match.group(1)[0] == fence_char
                and len(match.group(1)) >= fence_len
                and not line.strip()[len(match.group(1)):].strip()
            ):
                fence_char = ""
        if fence_char:
            findings.append(
                Finding(
                    "markdown-fences",
                    "warning",
                    _rel(root, path),
                    f"unclosed code fence opened at line {fence_start}",
                    line=fence_start,
                )
            )
    return findings


def _table_columns(line: str) -> int:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return len(TABLE_CELL_SPLIT_RE.split(stripped))


def check_markdown_tables(root: Path, ignore=()) -> list[Finding]:
    findings: list[Finding] = []
    for path in _walk_files(root, ignore):
        if path.suffix.lower() not in (".md", ".markdown"):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        cleaned = []
        fence_char = ""
        fence_len = 0
        for line in text.splitlines():
            match = FENCE_LINE_RE.match(line)
            if fence_char:
                if (
                    match
                    and match.group(1)[0] == fence_char
                    and len(match.group(1)) >= fence_len
                    and not line.strip()[len(match.group(1)):].strip()
                ):
                    fence_char = ""
                cleaned.append("")
                continue
            if match:
                fence_char = match.group(1)[0]
                fence_len = len(match.group(1))
                cleaned.append("")
                continue
            cleaned.append(line)
        for index in range(len(cleaned) - 1):
            header = cleaned[index]
            separator = cleaned[index + 1]
            if "|" not in header or not TABLE_SEPARATOR_RE.match(separator):
                continue
            header_cols = _table_columns(header)
            separator_cols = _table_columns(separator)
            if header_cols != separator_cols:
                findings.append(
                    Finding(
                        "markdown-tables",
                        "warning",
                        _rel(root, path),
                        f"table header has {header_cols} columns but separator has {separator_cols}",
                        line=index + 1,
                    )
                )
    return findings


MD_HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s+\S")


def check_markdown_headings(root: Path, ignore=()) -> list[Finding]:
    findings: list[Finding] = []
    for path in _walk_files(root, ignore):
        if path.suffix.lower() not in (".md", ".markdown"):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        previous = 0
        for lineno, line in _iter_non_fence_lines(text):
            match = MD_HEADING_RE.match(line)
            if not match:
                continue
            level = len(match.group(1))
            if previous and level > previous + 1:
                findings.append(
                    Finding(
                        "markdown-headings",
                        "warning",
                        _rel(root, path),
                        f"heading level jumps from {previous} to {level}",
                        line=lineno,
                    )
                )
            previous = level
    return findings


def _is_text_file(path: Path) -> bool:
    return path.suffix.lower() in TEXT_SUFFIXES or path.name in (".env", ".env.example")


def check_secrets(root: Path, max_scan_bytes: int = 1_000_000, ignore=()) -> list[Finding]:
    findings: list[Finding] = []
    for path in _walk_files(root, ignore):
        if not _is_text_file(path):
            continue
        try:
            if path.stat().st_size > max_scan_bytes:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            for name, pattern in SECRET_PATTERNS:
                if pattern.search(line):
                    findings.append(Finding("secrets", "error", _rel(root, path), f"possible {name} committed", line=lineno))
    return findings


def check_merge_conflicts(root: Path, max_scan_bytes: int = 1_000_000, ignore=()) -> list[Finding]:
    findings: list[Finding] = []
    for path in _walk_files(root, ignore):
        try:
            if path.stat().st_size > max_scan_bytes:
                continue
            data = path.read_bytes()
        except OSError:
            continue
        if b"\x00" in data:
            continue
        text = data.decode("utf-8", errors="ignore")
        for lineno, line in enumerate(text.splitlines(), 1):
            for marker in CONFLICT_MARKERS:
                if line.startswith(marker):
                    findings.append(
                        Finding("merge-conflicts", "error", _rel(root, path), f"unresolved merge conflict marker: {marker.strip()}", line=lineno)
                    )
    return findings


def _count_matches(root: Path, patterns, ignore=()) -> tuple[int, list[str]]:
    matched = set()
    invalid = []
    for pattern in patterns:
        pure = pattern.strip()
        if not pure or pure.startswith("/") or ".." in Path(pure).parts or "\\" in pure:
            invalid.append(pattern)
            continue
        try:
            candidates = glob.glob(pure, root_dir=root, recursive=True)
        except (ValueError, NotImplementedError):
            invalid.append(pattern)
            continue
        for rel in candidates:
            parts = Path(rel).parts
            if any(part in SKIP_DIRS for part in parts):
                continue
            rel_posix = Path(rel).as_posix()
            if ignore and _matches_ignore(rel_posix, ignore):
                continue
            if (root / rel).is_file():
                matched.add(rel_posix)
    return len(matched), invalid


def check_stale_counts(root: Path, ignore=()) -> list[Finding]:
    findings: list[Finding] = []
    for path in _walk_files(root, ignore):
        if path.suffix.lower() not in (".md", ".markdown"):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for lineno, raw_line in _iter_non_fence_lines(text):
            for match in COUNT_MARKER_RE.finditer(raw_line):
                expected = int(match.group(1))
                patterns = COUNT_GLOB_RE.findall(match.group(2))
                actual, invalid = _count_matches(root, patterns, ignore)
                rel = _rel(root, path)
                for bad in invalid:
                    findings.append(Finding("stale-counts", "error", rel, f"invalid count pattern: {bad}", line=lineno))
                if not invalid and expected != actual:
                    findings.append(
                        Finding(
                            "stale-counts",
                            "error",
                            rel,
                            f"count mismatch: expected {expected}, matched {actual} file(s)",
                            line=lineno,
                        )
                    )
    return findings


WORKFLOW_DIR = ".github/workflows"
PERMISSIONS_RE = re.compile(r"^\s*permissions\s*:")


def check_workflow_permissions(root: Path, ignore=()) -> list[Finding]:
    findings: list[Finding] = []
    workflow_dir = root / WORKFLOW_DIR
    if not workflow_dir.is_dir():
        return findings
    for path in sorted(workflow_dir.iterdir()):
        if not path.is_file() or path.suffix.lower() not in (".yml", ".yaml"):
            continue
        rel = _rel(root, path)
        if _matches_ignore(rel, ignore):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        lines = [line for line in text.splitlines() if not line.lstrip().startswith("#")]
        if not any(PERMISSIONS_RE.match(line) for line in lines):
            findings.append(
                Finding(
                    "workflow-permissions",
                    "warning",
                    rel,
                    "workflow does not declare permissions; add a top-level permissions block",
                )
            )
    return findings


DEPRECATED_COMMANDS_RE = re.compile(r"::(set-output|save-state|set-env|add-path)\b")


def check_workflow_deprecated_commands(root: Path, ignore=()) -> list[Finding]:
    findings: list[Finding] = []
    workflow_dir = root / WORKFLOW_DIR
    if not workflow_dir.is_dir():
        return findings
    for path in sorted(workflow_dir.iterdir()):
        if not path.is_file() or path.suffix.lower() not in (".yml", ".yaml"):
            continue
        rel = _rel(root, path)
        if _matches_ignore(rel, ignore):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            if line.lstrip().startswith("#"):
                continue
            match = DEPRECATED_COMMANDS_RE.search(line)
            if not match:
                continue
            findings.append(
                Finding(
                    "workflow-deprecated-commands",
                    "warning",
                    rel,
                    f"deprecated workflow command ::{match.group(1)}; use $GITHUB_OUTPUT/$GITHUB_STATE/$GITHUB_ENV/$GITHUB_PATH instead",
                    line=number,
                )
            )
    return findings


PULL_REQUEST_TARGET_RE = re.compile(r"^\s*pull_request_target\s*:")


def check_workflow_pull_request_target(root: Path, ignore=()) -> list[Finding]:
    findings: list[Finding] = []
    workflow_dir = root / WORKFLOW_DIR
    if not workflow_dir.is_dir():
        return findings
    for path in sorted(workflow_dir.iterdir()):
        if not path.is_file() or path.suffix.lower() not in (".yml", ".yaml"):
            continue
        rel = _rel(root, path)
        if _matches_ignore(rel, ignore):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            if line.lstrip().startswith("#"):
                continue
            if PULL_REQUEST_TARGET_RE.match(line):
                findings.append(
                    Finding(
                        "workflow-pull-request-target",
                        "warning",
                        rel,
                        "workflow uses pull_request_target; do not check out or run untrusted pull request code with secrets",
                        line=number,
                    )
                )
    return findings


ACTION_USE_RE = re.compile(r"^\s*(?:-\s+)?uses:\s*['\"]?([^\s'\"#]+)")
MOVING_ACTION_REFS = {"main", "master", "head", "latest"}


def check_workflow_action_refs(root: Path, ignore=()) -> list[Finding]:
    findings: list[Finding] = []
    workflow_dir = root / WORKFLOW_DIR
    if not workflow_dir.is_dir():
        return findings
    for path in sorted(workflow_dir.iterdir()):
        if not path.is_file() or path.suffix.lower() not in (".yml", ".yaml"):
            continue
        rel = _rel(root, path)
        if _matches_ignore(rel, ignore):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            if line.lstrip().startswith("#"):
                continue
            match = ACTION_USE_RE.match(line)
            if not match:
                continue
            target = match.group(1)
            if target.startswith(("./", "docker://")) or "${{" in target:
                continue
            if "@" not in target:
                findings.append(
                    Finding(
                        "workflow-action-refs",
                        "warning",
                        rel,
                        f"action reference {target} has no @ref; pin a tag or commit SHA",
                        line=number,
                    )
                )
                continue
            name, ref = target.rsplit("@", 1)
            if not name or not ref:
                findings.append(
                    Finding(
                        "workflow-action-refs",
                        "warning",
                        rel,
                        f"action reference {target} is malformed; expected owner/repo@ref",
                        line=number,
                    )
                )
                continue
            normalized = ref.lower()
            if normalized in MOVING_ACTION_REFS or normalized.startswith("refs/heads/"):
                findings.append(
                    Finding(
                        "workflow-action-refs",
                        "warning",
                        rel,
                        f"action {target} uses a moving branch ref; pin a tag or commit SHA",
                        line=number,
                    )
                )
    return findings


JOBS_KEY_RE = re.compile(r"^jobs\s*:\s*(?:#.*)?$")
JOB_KEY_RE = re.compile(r"^(\s+)([A-Za-z_][\w-]*)\s*:\s*(?:#.*)?$")
TIMEOUT_RE = re.compile(r"^\s*timeout-minutes\s*:")


def _iter_workflow_jobs(text: str):
    jobs = []
    in_jobs = False
    job_indent = None
    prop_indent = None
    current = None
    for number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not in_jobs:
            if JOBS_KEY_RE.match(line):
                in_jobs = True
                job_indent = None
                prop_indent = None
                current = None
            continue
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        if indent == 0:
            if current is not None:
                jobs.append(tuple(current))
            current = None
            in_jobs = False
            continue
        if job_indent is None:
            job_indent = indent
        if indent == job_indent:
            match = JOB_KEY_RE.match(line)
            if match:
                if current is not None:
                    jobs.append(tuple(current))
                current = [match.group(2), number, False]
                prop_indent = None
            continue
        if current is not None:
            if prop_indent is None:
                prop_indent = indent
            if indent == prop_indent and TIMEOUT_RE.match(line):
                current[2] = True
    if current is not None:
        jobs.append(tuple(current))
    return jobs


def check_workflow_job_timeout(root: Path, ignore=()) -> list[Finding]:
    findings: list[Finding] = []
    workflow_dir = root / WORKFLOW_DIR
    if not workflow_dir.is_dir():
        return findings
    for path in sorted(workflow_dir.iterdir()):
        if not path.is_file() or path.suffix.lower() not in (".yml", ".yaml"):
            continue
        rel = _rel(root, path)
        if _matches_ignore(rel, ignore):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for name, line, has_timeout in _iter_workflow_jobs(text):
            if not has_timeout:
                findings.append(
                    Finding(
                        "workflow-job-timeout",
                        "warning",
                        rel,
                        f"job {name} has no timeout-minutes; GitHub Actions defaults to 360 minutes",
                        line=line,
                    )
                )
    return findings


SCRIPT_COMMANDS = {"node", "python", "python3", "bash", "sh", "bun"}
SCRIPT_STOP_FLAGS = {"-c", "-e", "-m", "--eval", "--print"}
SCRIPT_ARG_FLAGS = {"--require", "-r", "--loader", "--import", "--env-file"}


def _script_paths(command: str) -> list[str]:
    tokens = command.split()
    if not tokens or tokens[0] not in SCRIPT_COMMANDS:
        return []
    paths: list[str] = []
    skip_next = False
    for token in tokens[1:]:
        if skip_next:
            skip_next = False
            continue
        if token in SCRIPT_STOP_FLAGS:
            break
        if token.startswith("-"):
            if token in SCRIPT_ARG_FLAGS:
                skip_next = True
            continue
        paths.append(token)
        break
    return paths


def check_package_scripts(root: Path) -> list[Finding]:
    package_path = root / "package.json"
    if not package_path.is_file():
        return []
    try:
        package = json.loads(package_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return []
    if not isinstance(package, dict):
        return []
    scripts = package.get("scripts")
    if not isinstance(scripts, dict):
        return []
    findings: list[Finding] = []
    for name, value in scripts.items():
        if not isinstance(value, str):
            continue
        for part in re.split(r"&&|\|\||;", value):
            for token in _script_paths(part.strip()):
                if "$" in token or "://" in token:
                    continue
                if not ("/" in token or "." in token):
                    continue
                if (root / token).is_file():
                    continue
                findings.append(
                    Finding(
                        "package-scripts",
                        "warning",
                        "package.json",
                        f'script "{name}" references missing file: {token}',
                    )
                )
    return findings


PATH_FILTER_RE = re.compile(r"^(\s*)paths(?:-ignore)?\s*:\s*(?:#.*)?$")
PATH_ITEM_RE = re.compile(r"^(\s*)-\s+['\"]?([^'\"#]+?)['\"]?\s*(?:#.*)?$")


def _workflow_path_filters(text: str):
    items = []
    lines = text.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        if line.lstrip().startswith("#"):
            index += 1
            continue
        match = PATH_FILTER_RE.match(line)
        if not match:
            index += 1
            continue
        base_indent = len(match.group(1))
        index += 1
        while index < len(lines):
            item_line = lines[index]
            stripped = item_line.strip()
            if not stripped or stripped.startswith("#"):
                index += 1
                continue
            indent = len(item_line) - len(item_line.lstrip(" "))
            if indent <= base_indent:
                break
            item = PATH_ITEM_RE.match(item_line)
            if item:
                items.append((item.group(2).strip(), index + 1))
            index += 1
    return items


def _path_pattern_regex(pattern: str) -> re.Pattern:
    parts = []
    index = 0
    while index < len(pattern):
        if pattern.startswith("**/", index):
            parts.append("(?:.*/)?")
            index += 3
        elif pattern.startswith("**", index):
            parts.append(".*")
            index += 2
        elif pattern[index] == "*":
            parts.append("[^/]*")
            index += 1
        elif pattern[index] == "?":
            parts.append("[^/]")
            index += 1
        else:
            parts.append(re.escape(pattern[index]))
            index += 1
    return re.compile("^" + "".join(parts) + "$")


def check_workflow_paths(root: Path, ignore=()) -> list[Finding]:
    findings: list[Finding] = []
    workflow_dir = root / WORKFLOW_DIR
    if not workflow_dir.is_dir():
        return findings
    files = [_rel(root, path) for path in _walk_files(root, ignore)]
    for path in sorted(workflow_dir.iterdir()):
        if not path.is_file() or path.suffix.lower() not in (".yml", ".yaml"):
            continue
        rel = _rel(root, path)
        if _matches_ignore(rel, ignore):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for pattern, number in _workflow_path_filters(text):
            regex = _path_pattern_regex(pattern)
            if any(regex.match(candidate) for candidate in files):
                continue
            findings.append(
                Finding(
                    "workflow-paths",
                    "warning",
                    rel,
                    f"paths filter pattern matches no files: {pattern}",
                    line=number,
                )
            )
    return findings


def check_package_fields(root: Path) -> list[Finding]:
    package_path = root / "package.json"
    if not package_path.is_file():
        return []
    try:
        package = json.loads(package_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return []
    if not isinstance(package, dict):
        return []
    findings: list[Finding] = []
    for field in ("name", "version"):
        value = package.get(field)
        if not isinstance(value, str) or not value.strip():
            findings.append(Finding("package-fields", "error", "package.json", f"missing or empty {field}"))
    for field in ("description", "license"):
        value = package.get(field)
        if not isinstance(value, str) or not value.strip():
            findings.append(Finding("package-fields", "warning", "package.json", f"missing {field}"))
    scripts = package.get("scripts")
    if not isinstance(scripts, dict) or not scripts:
        findings.append(Finding("package-fields", "warning", "package.json", "missing or empty scripts"))
    return findings


def check_large_files(root: Path, max_bytes: int = 1_000_000, ignore=()) -> list[Finding]:
    findings: list[Finding] = []
    for path in _walk_files(root, ignore):
        try:
            size = path.stat().st_size
        except OSError:
            continue
        if size > max_bytes:
            findings.append(Finding("large-files", "warning", _rel(root, path), f"file is {size} bytes (limit {max_bytes})"))
    return findings


def run_all(root: Path, max_file_bytes: int = 1_000_000, ignore=(), disabled=()) -> list[Finding]:
    findings: list[Finding] = []
    disabled = set(disabled)
    if "required-files" not in disabled:
        findings.extend(check_required_files(root))
    if "gitignore-content" not in disabled:
        findings.extend(check_gitignore_content(root))
    if "license-content" not in disabled:
        findings.extend(check_license_content(root))
    if "license-mismatch" not in disabled:
        findings.extend(check_license_mismatch(root))
    if "community-files" not in disabled:
        findings.extend(check_community_files(root))
    if "readme-sections" not in disabled:
        findings.extend(check_readme_sections(root))
    if "readme-title" not in disabled:
        findings.extend(check_readme_title(root))
    if "readme-image-alt" not in disabled:
        findings.extend(check_readme_image_alt(root))
    if "docs-index" not in disabled:
        findings.extend(check_docs_index(root, ignore))
    if "local-links" not in disabled:
        findings.extend(check_local_links(root, ignore))
    if "markdown-fences" not in disabled:
        findings.extend(check_markdown_fences(root, ignore=ignore))
    if "markdown-tables" not in disabled:
        findings.extend(check_markdown_tables(root, ignore=ignore))
    if "markdown-headings" not in disabled:
        findings.extend(check_markdown_headings(root, ignore=ignore))
    if "secrets" not in disabled:
        findings.extend(check_secrets(root, ignore=ignore))
    if "merge-conflicts" not in disabled:
        findings.extend(check_merge_conflicts(root, ignore=ignore))
    if "stale-counts" not in disabled:
        findings.extend(check_stale_counts(root, ignore=ignore))
    if "workflow-permissions" not in disabled:
        findings.extend(check_workflow_permissions(root, ignore=ignore))
    if "workflow-action-refs" not in disabled:
        findings.extend(check_workflow_action_refs(root, ignore=ignore))
    if "workflow-job-timeout" not in disabled:
        findings.extend(check_workflow_job_timeout(root, ignore=ignore))
    if "workflow-paths" not in disabled:
        findings.extend(check_workflow_paths(root, ignore=ignore))
    if "workflow-deprecated-commands" not in disabled:
        findings.extend(check_workflow_deprecated_commands(root, ignore=ignore))
    if "workflow-pull-request-target" not in disabled:
        findings.extend(check_workflow_pull_request_target(root, ignore=ignore))
    if "package-fields" not in disabled:
        findings.extend(check_package_fields(root))
    if "package-scripts" not in disabled:
        findings.extend(check_package_scripts(root))
    if "large-files" not in disabled:
        findings.extend(check_large_files(root, max_bytes=max_file_bytes, ignore=ignore))
    return findings


BASELINE_VERSION = 1


def finding_fingerprint(finding: Finding) -> tuple:
    return (finding.check, finding.path, finding.message)


def baseline_payload(findings) -> dict:
    entries = []
    seen = set()
    for finding in findings:
        key = finding_fingerprint(finding)
        if key in seen:
            continue
        seen.add(key)
        entries.append({"check": finding.check, "path": finding.path, "message": finding.message})
    entries.sort(key=lambda item: (item["check"], item["path"], item["message"]))
    return {"version": BASELINE_VERSION, "findings": entries}


def load_baseline(text: str) -> set:
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid baseline JSON: {exc}") from exc
    if not isinstance(payload, dict) or payload.get("version") != BASELINE_VERSION or not isinstance(payload.get("findings"), list):
        raise ValueError("invalid baseline file: expected version 1 and a findings list")
    keys = set()
    for item in payload["findings"]:
        if not isinstance(item, dict) or not all(isinstance(item.get(key), str) for key in ("check", "path", "message")):
            raise ValueError("invalid baseline entry: check, path and message must be strings")
        keys.add((item["check"], item["path"], item["message"]))
    return keys


def filter_new_findings(findings, baseline_keys) -> list[Finding]:
    return [finding for finding in findings if finding_fingerprint(finding) not in baseline_keys]


def summarize(findings: list[Finding]) -> dict:
    counts = {"error": 0, "warning": 0, "info": 0}
    for finding in findings:
        counts[finding.severity] = counts.get(finding.severity, 0) + 1
    counts["total"] = len(findings)
    return counts


def format_report(findings: list[Finding], root: Path) -> str:
    summary = summarize(findings)
    lines = [
        f"repo-doctor: {root}",
        f"summary: {summary['error']} error(s), {summary['warning']} warning(s), {summary['info']} info, {summary['total']} total",
    ]
    order = {"error": 0, "warning": 1, "info": 2}
    for finding in sorted(findings, key=lambda item: (order.get(item.severity, 9), item.path, item.line or 0)):
        location = f"{finding.path}:{finding.line}" if finding.line else finding.path
        lines.append(f"[{finding.severity}] {finding.check} {location}: {finding.message}")
    if not findings:
        lines.append("no findings - repository looks healthy")
    return "\n".join(lines)


def format_markdown(findings: list[Finding], root: Path) -> str:
    summary = summarize(findings)
    lines = [
        "## repo-doctor report",
        "",
        f"- Root: `{root}`",
        f"- Summary: {summary['error']} error(s), {summary['warning']} warning(s), {summary['info']} info, {summary['total']} total",
        "",
    ]
    if not findings:
        lines.append("No findings - repository looks healthy.")
        return "\n".join(lines)
    order = {"error": 0, "warning": 1, "info": 2}
    lines.append("| Severity | Check | Location | Message |")
    lines.append("| --- | --- | --- | --- |")
    for finding in sorted(findings, key=lambda item: (order.get(item.severity, 9), item.path, item.line or 0)):
        location = f"{finding.path}:{finding.line}" if finding.line else finding.path
        message = finding.message.replace("|", "\\|")
        lines.append(f"| {finding.severity} | {finding.check} | `{location}` | {message} |")
    return "\n".join(lines)


def _escape_github_data(text: str) -> str:
    return text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def _sarif_run(root: Path, findings: list[Finding]) -> dict:
    rules = []
    seen = set()
    results = []
    for finding in findings:
        if finding.check not in seen:
            seen.add(finding.check)
            rules.append(
                {
                    "id": finding.check,
                    "shortDescription": {"text": CHECK_DESCRIPTIONS.get(finding.check, finding.check)},
                }
            )
        result = {
            "ruleId": finding.check,
            "level": SARIF_LEVELS.get(finding.severity, "note"),
            "message": {"text": finding.message},
        }
        if finding.path and finding.path != ".":
            physical = {"artifactLocation": {"uri": finding.path}}
            if finding.line:
                physical["region"] = {"startLine": finding.line}
            result["locations"] = [{"physicalLocation": physical}]
        results.append(result)
    return {
        "tool": {"driver": {"name": "repo-doctor", "version": __version__, "rules": rules}},
        "results": results,
    }


def format_sarif(reports) -> str:
    runs = [_sarif_run(root, findings) for root, findings in reports]
    payload = {"$schema": SARIF_SCHEMA, "version": "2.1.0", "runs": runs}
    return json.dumps(payload, ensure_ascii=False, indent=2)


JUNIT_HEADER = '<?xml version="1.0" encoding="utf-8"?>'


def _xml_escape(text: str) -> str:
    cleaned = "".join(ch for ch in text if ch in "\t\n\r" or ord(ch) >= 0x20)
    return (
        cleaned.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


def format_junit(reports) -> str:
    order = {"error": 0, "warning": 1, "info": 2}
    suites = []
    total_tests = 0
    total_failures = 0
    for root, findings in reports:
        ordered = sorted(findings, key=lambda item: (order.get(item.severity, 9), item.path, item.line or 0))
        lines = []
        if ordered:
            tests = len(ordered)
            for finding in ordered:
                location = f"{finding.path}:{finding.line}" if finding.line else finding.path
                message = _xml_escape(finding.message)
                body = _xml_escape(f"[{finding.severity}] {finding.check} {location}: {finding.message}")
                lines.append(
                    f'    <testcase classname="repo-doctor.{_xml_escape(finding.check)}" name="{_xml_escape(location)}">'
                )
                lines.append(f'      <failure type="{_xml_escape(finding.severity)}" message="{message}">{body}</failure>')
                lines.append("    </testcase>")
        else:
            tests = 1
            lines.append('    <testcase classname="repo-doctor" name="no findings"/>')
        suite_name = _xml_escape(f"repo-doctor: {root.name or str(root)}")
        suites.append(
            f'  <testsuite name="{suite_name}" tests="{tests}" failures="{len(ordered)}" errors="0">\n'
            + "\n".join(lines)
            + "\n  </testsuite>"
        )
        total_tests += tests
        total_failures += len(ordered)
    head = (
        JUNIT_HEADER
        + "\n"
        + f'<testsuites name="repo-doctor" tests="{total_tests}" failures="{total_failures}" errors="0">'
    )
    return "\n".join([head] + suites + ["</testsuites>"])


HTML_STYLE = (
    "body{font-family:system-ui,-apple-system,'Segoe UI',sans-serif;margin:2rem;color:#1f2328;background:#fff}"
    "h1{font-size:1.4rem}h2{font-size:1.1rem;margin-top:2rem}"
    "table{border-collapse:collapse;width:100%;margin-top:.75rem;font-size:.9rem}"
    "th,td{border:1px solid #d0d7de;padding:.4rem .6rem;text-align:left;vertical-align:top}"
    "th{background:#f6f8fa}"
    ".summary span{display:inline-block;margin-right:1rem}"
    ".sev-error{color:#b42318;font-weight:600}.sev-warning{color:#9a6700;font-weight:600}.sev-info{color:#0969da;font-weight:600}"
    "code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.85rem}"
)


def format_html(reports) -> str:
    parts = [
        "<!DOCTYPE html>",
        '<html lang="zh-CN">',
        "<head>",
        '<meta charset="utf-8">',
        "<title>repo-doctor report</title>",
        f"<style>{HTML_STYLE}</style>",
        "</head>",
        "<body>",
        "<h1>repo-doctor report</h1>",
    ]
    for root, findings in reports:
        summary = summarize(findings)
        parts.append(f"<h2>{escape(str(root))}</h2>")
        parts.append(
            '<p class="summary">'
            f"<span>{summary['error']} error(s)</span>"
            f"<span>{summary['warning']} warning(s)</span>"
            f"<span>{summary['info']} info</span>"
            f"<span>{summary['total']} total</span>"
            "</p>"
        )
        if not findings:
            parts.append("<p>no findings - repository looks healthy</p>")
            continue
        parts.append(
            "<table><thead><tr><th>severity</th><th>check</th><th>path</th><th>line</th><th>message</th></tr></thead><tbody>"
        )
        for finding in findings:
            line = "" if finding.line is None else str(finding.line)
            parts.append(
                "<tr>"
                f'<td class="sev-{escape(finding.severity)}">{escape(finding.severity)}</td>'
                f"<td><code>{escape(finding.check)}</code></td>"
                f"<td><code>{escape(finding.path)}</code></td>"
                f"<td>{line}</td>"
                f"<td>{escape(finding.message)}</td>"
                "</tr>"
            )
        parts.append("</tbody></table>")
    parts += ["</body>", "</html>"]
    return "\n".join(parts)


def format_github(findings: list[Finding], root: Path) -> str:
    order = {"error": 0, "warning": 1, "info": 2}
    lines = []
    for finding in sorted(findings, key=lambda item: (order.get(item.severity, 9), item.path, item.line or 0)):
        level = GITHUB_LEVELS.get(finding.severity, "notice")
        properties = []
        if finding.path and finding.path != ".":
            properties.append(f"file={finding.path}")
            if finding.line:
                properties.append(f"line={finding.line}")
        prop_text = (" " + ",".join(properties)) if properties else ""
        lines.append(f"::{level}{prop_text}::{_escape_github_data(finding.message)}")
    return "\n".join(lines)
