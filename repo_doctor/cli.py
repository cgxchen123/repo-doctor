"""Command-line interface for repo-doctor."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .checks import format_report, run_all, summarize


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="repo-doctor",
        description="Check a repository for README, license, link, secret and large-file issues.",
    )
    parser.add_argument("path", nargs="?", default=".", help="repository directory to check (default: current directory)")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    parser.add_argument("--max-file-mb", type=float, default=1.0, help="size limit for the large-file check in MiB (default: 1)")
    parser.add_argument("--exit-zero", action="store_true", help="always exit with status 0 even when errors are found")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = Path(args.path).resolve()
    if not root.is_dir():
        print(f"repo-doctor: not a directory: {root}", file=sys.stderr)
        return 2
    max_bytes = int(args.max_file_mb * 1024 * 1024)
    if max_bytes <= 0:
        print("repo-doctor: --max-file-mb must be positive", file=sys.stderr)
        return 2
    findings = run_all(root, max_file_bytes=max_bytes)
    if args.json:
        payload = {
            "root": str(root),
            "summary": summarize(findings),
            "findings": [finding.to_dict() for finding in findings],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(format_report(findings, root))
    if args.exit_zero:
        return 0
    return 1 if any(finding.severity == "error" for finding in findings) else 0
