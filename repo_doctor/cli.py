"""Command-line interface for repo-doctor."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .checks import (
    CHECK_DESCRIPTIONS,
    SEVERITY_RANK,
    baseline_payload,
    filter_new_findings,
    format_github,
    format_html,
    format_junit,
    format_markdown,
    format_report,
    format_sarif,
    load_baseline,
    run_all,
    summarize,
)
from .config import CONFIG_NAME, DEFAULT_CONFIG_TEXT, ConfigError, resolve_config


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="repo-doctor",
        description="Check one or more repositories for README, license, link, secret and large-file issues.",
    )
    parser.add_argument("paths", nargs="*", help="repository directories to check (default: current directory)")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    parser.add_argument(
        "--format",
        choices=("text", "json", "markdown", "github", "sarif", "junit", "html"),
        default=None,
        help="output format: text (default), json, markdown, github, sarif, junit or html",
    )
    parser.add_argument("--output", metavar="PATH", help="write the report to a file instead of standard output")
    parser.add_argument(
        "--max-file-mb",
        type=float,
        default=None,
        help="size limit for the large-file check in MiB (default: config value or 1)",
    )
    parser.add_argument(
        "--config",
        metavar="PATH",
        help="path to a JSON config file (default: <path>/.repo-doctor.json, then <path>/pyproject.toml [tool.repo-doctor])",
    )
    parser.add_argument(
        "--ignore",
        action="append",
        metavar="PATTERN",
        help="additional path pattern to ignore (repeatable, merged with config ignore)",
    )
    parser.add_argument(
        "--disable",
        action="append",
        metavar="CHECK",
        help="check to skip by name (repeatable, merged with config disable)",
    )
    parser.add_argument(
        "--fail-on",
        choices=("error", "warning", "info"),
        default=None,
        help="lowest severity that makes the command exit with status 1 (default: config value or error)",
    )
    parser.add_argument(
        "--baseline",
        metavar="PATH",
        help="only report findings that are not listed in this baseline JSON file",
    )
    parser.add_argument(
        "--write-baseline",
        metavar="PATH",
        help="write the current findings to PATH as a baseline JSON file and exit",
    )
    parser.add_argument("--list-checks", action="store_true", help="list available checks and exit")
    parser.add_argument("--init", action="store_true", help="write a default .repo-doctor.json in the target directory and exit")
    parser.add_argument("--exit-zero", action="store_true", help="always exit with status 0 even when errors are found")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def _report_payload(root: Path, findings) -> dict:
    return {
        "root": str(root),
        "summary": summarize(findings),
        "findings": [finding.to_dict() for finding in findings],
    }


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.list_checks:
        if args.json or args.format == "json":
            payload = {
                "checks": [
                    {"name": name, "description": description}
                    for name, description in CHECK_DESCRIPTIONS.items()
                ]
            }
            print(json.dumps(payload, ensure_ascii=False, indent=2))
            return 0
        for name, description in CHECK_DESCRIPTIONS.items():
            print(f"{name}: {description}")
        return 0
    if args.init:
        target_dir = Path(args.paths[0] if args.paths else ".").resolve()
        if not target_dir.is_dir():
            print(f"repo-doctor: not a directory: {target_dir}", file=sys.stderr)
            return 2
        target = target_dir / CONFIG_NAME
        if target.exists():
            print(f"repo-doctor: config already exists: {target}", file=sys.stderr)
            return 2
        target.write_text(DEFAULT_CONFIG_TEXT, encoding="utf-8")
        print(f"repo-doctor: wrote {target}")
        return 0
    paths = args.paths or ["."]
    if len(paths) > 1 and args.config:
        print("repo-doctor: --config can only be used with a single path", file=sys.stderr)
        return 2
    if len(paths) > 1 and args.baseline:
        print("repo-doctor: --baseline can only be used with a single path", file=sys.stderr)
        return 2
    if len(paths) > 1 and args.write_baseline:
        print("repo-doctor: --write-baseline can only be used with a single path", file=sys.stderr)
        return 2
    if args.max_file_mb is not None and args.max_file_mb <= 0:
        print("repo-doctor: --max-file-mb must be positive", file=sys.stderr)
        return 2
    unknown_checks = [name for name in (args.disable or ()) if name not in CHECK_DESCRIPTIONS]
    if unknown_checks:
        print(f"repo-doctor: unknown check name(s): {', '.join(unknown_checks)}", file=sys.stderr)
        return 2
    reports = []
    raw_reports = []
    thresholds = []
    for raw in paths:
        root = Path(raw).resolve()
        if not root.is_dir():
            print(f"repo-doctor: not a directory: {root}", file=sys.stderr)
            return 2
        try:
            config = resolve_config(root, args.config)
        except ConfigError as exc:
            print(f"repo-doctor: {exc}", file=sys.stderr)
            return 2
        baseline_file = None
        if args.baseline:
            baseline_file = Path(args.baseline)
        elif config.baseline:
            baseline_file = (root / config.baseline).resolve()
        baseline_keys = None
        if baseline_file is not None:
            try:
                baseline_keys = load_baseline(baseline_file.read_text(encoding="utf-8"))
            except OSError as exc:
                print(f"repo-doctor: cannot read baseline {baseline_file}: {exc}", file=sys.stderr)
                return 2
            except ValueError as exc:
                print(f"repo-doctor: {exc}", file=sys.stderr)
                return 2
        max_file_mb = args.max_file_mb
        if max_file_mb is None:
            max_file_mb = config.max_file_mb if config.max_file_mb is not None else 1.0
        max_bytes = int(max_file_mb * 1024 * 1024)
        ignore = config.ignore + tuple(args.ignore or ())
        disabled = config.disable + tuple(args.disable or ())
        raw_findings = run_all(root, max_file_bytes=max_bytes, ignore=ignore, disabled=disabled)
        findings = filter_new_findings(raw_findings, baseline_keys) if baseline_keys is not None else raw_findings
        fail_on = args.fail_on or config.fail_on or "error"
        reports.append((root, findings))
        raw_reports.append((root, raw_findings))
        thresholds.append((SEVERITY_RANK[fail_on], findings))
    if args.write_baseline:
        payload = baseline_payload(raw_reports[0][1])
        target = Path(args.write_baseline)
        try:
            target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except OSError as exc:
            print(f"repo-doctor: cannot write {target}: {exc}", file=sys.stderr)
            return 2
        print(f"repo-doctor: wrote baseline {target} ({len(payload['findings'])} finding(s))")
        return 0
    output_format = "json" if args.json else (args.format or "text")
    if output_format == "json":
        if len(reports) == 1:
            payload = _report_payload(*reports[0])
        else:
            payload = {"reports": [_report_payload(root, findings) for root, findings in reports]}
        text = json.dumps(payload, ensure_ascii=False, indent=2)
    elif output_format == "markdown":
        text = "\n\n".join(format_markdown(findings, root) for root, findings in reports)
    elif output_format == "github":
        text = "\n\n".join(format_github(findings, root) for root, findings in reports)
    elif output_format == "sarif":
        text = format_sarif(reports)
    elif output_format == "junit":
        text = format_junit(reports)
    elif output_format == "html":
        text = format_html(reports)
    else:
        text = "\n\n".join(format_report(findings, root) for root, findings in reports)
    if args.output:
        target = Path(args.output)
        try:
            target.write_text(text + "\n", encoding="utf-8")
        except OSError as exc:
            print(f"repo-doctor: cannot write {target}: {exc}", file=sys.stderr)
            return 2
    else:
        print(text)
    if args.exit_zero:
        return 0
    return 1 if any(SEVERITY_RANK.get(f.severity, 0) >= threshold for threshold, findings in thresholds for f in findings) else 0
