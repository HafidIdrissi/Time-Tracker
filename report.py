#!/usr/bin/env python
"""Generate a local HTML activity report from SQLite."""

from __future__ import annotations

import argparse
import sqlite3
from datetime import date
from pathlib import Path
import re

from timetracker import __version__
from timetracker.categories import CategoryConfigError, load_categorizer
from timetracker.reporting import MAX_REPORT_DAY, MIN_REPORT_DAY, generate_report, validate_report_range


def parse_date(value: str) -> date:
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value, flags=re.ASCII) is None:
        raise argparse.ArgumentTypeError("expected format: YYYY-MM-DD")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("expected format: YYYY-MM-DD") from exc


def parse_path(value: str) -> Path:
    return Path(value).expanduser()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate a local HTML report from the activity database."
    )
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--date", type=parse_date, help="Day to analyze (YYYY-MM-DD)")
    selection.add_argument("--from", dest="start_date", type=parse_date, help="First day")
    parser.add_argument("--to", dest="end_date", type=parse_date, help="Last day, inclusive")
    parser.add_argument(
        "--database", type=parse_path, default=Path("data/activity.db"),
        help="Activity database path (supports ~)",
    )
    parser.add_argument(
        "--config", type=parse_path, default=None,
        help="Category configuration path (supports ~)",
    )
    parser.add_argument(
        "--output", type=parse_path, default=None,
        help="HTML report output path (supports ~)",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.end_date and not args.start_date:
        parser.error("--to must be used with --from")

    today = date.today()
    start_day = args.date or args.start_date or today
    end_day = args.date or args.end_date or start_day
    if end_day < start_day:
        parser.error("--to must be later than or equal to --from")
    try:
        validate_report_range(start_day, end_day)
    except ValueError:
        parser.error(
            f"dates must be between {MIN_REPORT_DAY:%Y-%m-%d} and {MAX_REPORT_DAY:%Y-%m-%d}"
        )

    config_path = args.config
    if config_path is None:
        config_path = Path("config.json")
        if not config_path.exists():
            config_path = Path("config.example.json")

    suffix = start_day.isoformat()
    if end_day != start_day:
        suffix += f"_{end_day.isoformat()}"
    output_path = args.output or Path(f"reports/report-{suffix}.html")

    try:
        categorizer = load_categorizer(config_path)
        result = generate_report(
            database_path=args.database,
            output_path=output_path,
            start_day=start_day,
            end_day=end_day,
            categorizer=categorizer,
        )
    except (CategoryConfigError, OSError, sqlite3.Error) as exc:
        parser.exit(1, f"Error: {exc}\n")

    print(f"Report generated: {result}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
