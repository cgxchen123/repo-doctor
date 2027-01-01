"""Command-line interface for repo-doctor."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .checks import CHECK_DESCRIPTIONS, format_markdown, format_report, run_all, summarize
from .config import ConfigError, resolve_config


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="repo-doctor",
        description="Check a repository for README, license, link, secret and large-file issues.",
    )
    parser.add_argument("path", nargs="?", default=".", help="repository directory to check (default: current directory)")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    parser.add_argument(
        "--format",
        choices=("text", "json", "markdown"),
        default=None,
        help="output format: text (default), json or markdown",
    )
    parser.add_argument(
        "--max-file-mb",
        type=float,
        default=None,
        help="size limit for the large-file check in MiB (default: config value or 1)",
    )
    parser.add_argument("--config", metavar="PATH", help="path to a .repo-doctor.json config file (default: <path>/.repo-doctor.json)")
    parser.add_argument(
        "--ignore",
        action="append",
        metavar="PATTERN",
        help="additional path pattern to ignore (repeatable, merged with config ignore)",
    )
    parser.add_argument("--list-checks", action="store_true", help="list available checks and exit")
    parser.add_argument("--exit-zero", action="store_true", help="always exit with status 0 even when errors are found")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.list_checks:
        for name, description in CHECK_DESCRIPTIONS.items():
            print(f"{name}: {description}")
        return 0
    root = Path(args.path).resolve()
    if not root.is_dir():
        print(f"repo-doctor: not a directory: {root}", file=sys.stderr)
        return 2
    try:
        config = resolve_config(root, args.config)
    except ConfigError as exc:
        print(f"repo-doctor: {exc}", file=sys.stderr)
        return 2
    max_file_mb = args.max_file_mb
    if max_file_mb is None:
        max_file_mb = config.max_file_mb if config.max_file_mb is not None else 1.0
    if max_file_mb <= 0:
        print("repo-doctor: --max-file-mb must be positive", file=sys.stderr)
        return 2
    max_bytes = int(max_file_mb * 1024 * 1024)
    ignore = config.ignore + tuple(args.ignore or ())
    findings = run_all(root, max_file_bytes=max_bytes, ignore=ignore, disabled=config.disable)
    output_format = "json" if args.json else (args.format or "text")
    if output_format == "json":
        payload = {
            "root": str(root),
            "summary": summarize(findings),
            "findings": [finding.to_dict() for finding in findings],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    elif output_format == "markdown":
        print(format_markdown(findings, root))
    else:
        print(format_report(findings, root))
    if args.exit_zero:
        return 0
    return 1 if any(finding.severity == "error" for finding in findings) else 0
