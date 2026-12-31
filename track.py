#!/usr/bin/env python
"""Command-line entry point for the Windows background tracker."""

from __future__ import annotations

import argparse
import logging
import math
import sqlite3
import threading
from pathlib import Path

from timetracker import __version__
from timetracker.database import ActivityDatabase
from timetracker.tracker import ActivityTracker
from timetracker.windows import WindowsActivityProvider


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Record the active Windows window locally."
    )
    parser.add_argument(
        "--database",
        type=Path,
        default=Path("data/activity.db"),
        help="SQLite database (default: data/activity.db)",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=5.0,
        help="Sampling interval in seconds (default: 5)",
    )
    parser.add_argument(
        "--idle-after",
        type=float,
        default=180.0,
        help="Idle threshold in seconds (default: 180)",
    )
    parser.add_argument(
        "--duration",
        type=float,
        default=None,
        help="Stop after this many seconds (default: run until Ctrl+C)",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )

    try:
        if not math.isfinite(args.interval) or args.interval <= 0:
            raise ValueError("--interval must be finite and greater than zero")
        if not math.isfinite(args.idle_after) or args.idle_after <= 0:
            raise ValueError("--idle-after must be finite and greater than zero")
        if args.duration is not None and (
            not math.isfinite(args.duration) or args.duration <= 0
        ):
            raise ValueError("--duration must be finite and greater than zero")
        if args.duration is not None and args.duration > threading.TIMEOUT_MAX:
            # threading.Timer raises OverflowError in its thread above this limit, so reject it up front.
            raise ValueError(f"--duration must be at most {threading.TIMEOUT_MAX:g} seconds")
        provider = WindowsActivityProvider()
        try:
            database_context = ActivityDatabase(args.database)
        except OSError as exc:
            # Only failures opening the database path are treated as expected here;
            # other OS errors keep their traceback.
            logging.error("%s", exc)
            return 1
        with database_context as database:
            tracker = ActivityTracker(
                database=database,
                provider=provider,
                poll_interval=args.interval,
                idle_threshold=args.idle_after,
            )
            deadline = None
            if args.duration is not None:
                # tracker.stop() only sets an event, so it is safe to call from the timer thread.
                deadline = threading.Timer(args.duration, tracker.stop)
                deadline.daemon = True
                deadline.start()
            try:
                tracker.run()
            except KeyboardInterrupt:
                tracker.stop()
            finally:
                if deadline is not None:
                    deadline.cancel()
    except (RuntimeError, ValueError, sqlite3.Error) as exc:
        logging.error("%s", exc)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
