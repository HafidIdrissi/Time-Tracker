from __future__ import annotations

import io
import csv
import json
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from timetracker.database import ActivityDatabase
from timetracker.exporting import EXPORT_FIELDS, export_activity, period_row
from timetracker.models import ActivityState



class ExportTests(unittest.TestCase):
    def _database(self, directory: Path) -> Path:
        path = directory / "activity.db"
        start = datetime(2026, 1, 15, 9, 0, tzinfo=timezone(timedelta(hours=1)))
        with ActivityDatabase(path) as database:
            period_id = database.create_period(
                ActivityState("notes.exe", 'Hello, "world"\nnext — café'), start
            )
            database.update_period(period_id, start, start + timedelta(minutes=5))
            idle_id = database.create_period(
                ActivityState("Idle", "Pause", is_idle=True), start + timedelta(minutes=5)
            )
            database.update_period(
                idle_id,
                start + timedelta(minutes=5),
                start + timedelta(minutes=6),
            )
        return path

    def test_csv_and_json_round_trip_without_changing_the_database(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = self._database(root)

            def snapshot() -> list[tuple[str, str, float, bool]]:
                with ActivityDatabase(source) as database:
                    return [
                        (period.application, period.window_title, period.duration_seconds, period.is_idle)
                        for period in database.all_periods()
                    ]

            before = snapshot()
            csv_path = export_activity(source, root / "out.csv", "csv")
            json_path = export_activity(source, root / "out.json", "json")

            with csv_path.open(encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(list(rows[0]), list(EXPORT_FIELDS))
            self.assertEqual(rows[0]["application"], "notes.exe")
            self.assertIn("Hello, \"world\"", rows[0]["window_title"])
            self.assertIn("\n", rows[0]["window_title"])
            self.assertIn("+", rows[0]["started_at"])
            self.assertEqual(rows[1]["is_idle"], "True")

            def reject_non_finite(value: str) -> None:
                raise ValueError(f"Invalid JSON constant: {value}")

            json_text = json_path.read_text(encoding="utf-8")
            payload = json.loads(
                json_text,
                parse_constant=reject_non_finite,
            )
            self.assertEqual(list(payload[0]), list(EXPORT_FIELDS))
            self.assertEqual(
                [row["application"] for row in payload],
                ["notes.exe", "Idle"],
            )
            self.assertEqual(
                [row["duration_seconds"] for row in payload],
                [300.0, 60.0],
            )
            self.assertIsInstance(payload[0]["application"], str)
            self.assertIsInstance(payload[0]["window_title"], str)
            self.assertIsInstance(payload[0]["started_at"], str)
            self.assertIsInstance(payload[0]["ended_at"], str)
            self.assertIsInstance(payload[0]["duration_seconds"], float)
            self.assertIsInstance(payload[0]["is_idle"], bool)
            self.assertEqual(payload[0]["window_title"], 'Hello, "world"\nnext — café')
            self.assertIn("café", json_text)
            self.assertTrue(payload[1]["is_idle"])
            self.assertIn("+", payload[0]["ended_at"])
            self.assertEqual(snapshot(), before)

    def test_json_rejects_non_finite_durations_atomically(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = self._database(root)
            with ActivityDatabase(source) as database:
                source_rows = database.all_periods()
            original_destination = "keep existing export"
            destination = root / "out.json"
            unrelated_sibling = root / ".out.json.keep.tmp"
            unrelated_sibling.write_bytes(b"keep this unrelated temporary-pattern sibling")

            for duration in (float("inf"), float("-inf"), float("nan")):
                with self.subTest(duration=duration):
                    destination.write_text(original_destination, encoding="utf-8")
                    invalid_period = replace(
                        source_rows[0],
                        duration_seconds=duration,
                    )
                    temporary_files_before = set(root.glob(".out.json.*.tmp"))

                    with mock.patch.object(
                        ActivityDatabase,
                        "iter_periods",
                        return_value=(period for period in [invalid_period]),
                    ):
                        with self.assertRaisesRegex(ValueError, "finite.*duration_seconds"):
                            export_activity(source, destination, "json")

                    temporary_files_after = set(root.glob(".out.json.*.tmp"))
                    self.assertEqual(
                        destination.read_text(encoding="utf-8"),
                        original_destination,
                    )
                    self.assertEqual(temporary_files_after, temporary_files_before)
                    self.assertEqual(
                        unrelated_sibling.read_bytes(),
                        b"keep this unrelated temporary-pattern sibling",
                    )
                    with ActivityDatabase(source) as database:
                        self.assertEqual(database.all_periods(), source_rows)

    def test_mid_stream_failure_preserves_destination(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = self._database(root)

            with ActivityDatabase(source) as database:
                source_rows = database.all_periods()

            def failing_iterator():
                yield source_rows[0]
                yield source_rows[1]
                raise RuntimeError("Simulated read failure")

            for file_format in ("csv", "json"):
                with self.subTest(file_format=file_format):
                    destination = root / f"out.{file_format}"
                    original_destination = "keep existing export"
                    destination.write_text(original_destination, encoding="utf-8")

                    temporary_files_before = set(root.glob("*.tmp"))

                    with mock.patch.object(
                        ActivityDatabase,
                        "iter_periods",
                        return_value=failing_iterator(),
                    ):
                        with self.assertRaisesRegex(RuntimeError, "Simulated read failure"):
                            export_activity(source, destination, file_format)

                    self.assertEqual(
                        destination.read_text(encoding="utf-8"),
                        original_destination,
                    )

                    self.assertEqual(
                        set(root.glob("*.tmp")),
                        temporary_files_before,
                    )

    def test_write_and_replace_failures_preserve_existing_exports(self) -> None:
        cases = (
            ("csv", csv.DictWriter, "writerows"),
            ("json", json, "dumps"),
            ("csv", Path, "replace"),
            ("json", Path, "replace"),
        )
        for file_format, owner, operation in cases:
            with self.subTest(file_format=file_format, operation=operation), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                source = self._database(root)
                with ActivityDatabase(source) as database:
                    original_periods = database.all_periods()

                output = root / "exports"
                output.mkdir()
                destination = output / f"activity.{file_format}"
                sibling = output / f".{destination.name}.unrelated.tmp"
                destination.write_bytes(b"previous export\r\n")
                sibling.write_bytes(b"unrelated file")

                with mock.patch.object(owner, operation, side_effect=OSError("injected failure")):
                    with self.assertRaisesRegex(OSError, "injected failure"):
                        export_activity(source, destination, file_format)

                self.assertEqual(destination.read_bytes(), b"previous export\r\n")
                self.assertEqual(sibling.read_bytes(), b"unrelated file")
                self.assertEqual(set(output.iterdir()), {destination, sibling})
                with ActivityDatabase(source) as database:
                    self.assertEqual(database.all_periods(), original_periods)

                export_activity(source, destination, file_format)
                with destination.open(encoding="utf-8", newline="") as handle:
                    rows = list(csv.DictReader(handle)) if file_format == "csv" else json.load(handle)
                self.assertEqual([row["application"] for row in rows], ["notes.exe", "Idle"])

    def test_cursor_closes_on_early_termination(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source = self._database(Path(directory))

            with ActivityDatabase(source) as database:
                cursor = mock.MagicMock()
                cursor.__iter__.return_value = iter([mock.Mock()])

                with mock.patch.object(database, "connection") as connection:
                    connection.execute.return_value = cursor

                    with mock.patch.object(database, "_period_from_row"):
                        periods = database.iter_periods()
                        next(periods)
                        cursor.close.assert_not_called()
                        periods.close()
                        cursor.close.assert_called_once()

    def test_connection_closes_after_export(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = self._database(root)
            database = ActivityDatabase(source)

            with mock.patch(
                "timetracker.exporting.ActivityDatabase",
                return_value=database,
            ):
                export_activity(source, root / "mock_export_data.json", "json")

            with self.assertRaises(sqlite3.ProgrammingError):
                database.connection.execute("SELECT application FROM activity_periods")

    def test_connection_closes_after_failure(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = self._database(root)
            database = ActivityDatabase(source)

            with mock.patch(
                "timetracker.exporting.ActivityDatabase",
                return_value=database,
            ):
                with mock.patch(
                    "timetracker.exporting.period_row",
                    side_effect=RuntimeError("Conversion failed"),
                ):
                    with self.assertRaisesRegex(RuntimeError, "Conversion failed"):
                        export_activity(source, root / "mock_export_data.json", "json")

            with self.assertRaises(sqlite3.ProgrammingError):
                database.connection.execute("SELECT 1")

    def test_empty_database_export(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "empty.db"

            with ActivityDatabase(source):
                pass

            destination = root / "empty.json"
            export_activity(source, destination, "json")

            self.assertEqual(
                destination.read_text(encoding="utf-8"),
                "[]\n",
        )

    def test_directory_source_is_rejected_without_writing(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "activity_dir"
            source.mkdir()

            existing = root / "existing.json"
            existing.write_text("keep existing export", encoding="utf-8")
            new_destination = root / "new_dir" / "out.json"

            for destination in (existing, new_destination):
                with self.subTest(destination=destination.name):
                    with self.assertRaisesRegex(ValueError, "must be a file"):
                        export_activity(source, destination, "json")
                    self.assertFalse((root / "new_dir").exists())
                    self.assertEqual(
                        list(root.glob("**/.*.tmp")),
                        [],
                    )

            self.assertEqual(existing.read_text(encoding="utf-8"), "keep existing export")

    def test_json_streaming_equivalence(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = self._database(root)
            destination = root / "out.json"

            with ActivityDatabase(source) as database:
                rows = [
                    period_row(period)
                    for period in database.all_periods()
                ]

            expected = json.dumps(
                rows,
                ensure_ascii=False,
                indent=2,
                allow_nan=False,
            ) + "\n"

            export_activity(source, destination, "json")

            self.assertEqual(
                destination.read_text(encoding="utf-8"),
                expected,
            )

    def test_csv_streaming_equivalence(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = self._database(root)
            destination = root / "out.csv"

            with ActivityDatabase(source) as database:
                rows = [
                    period_row(period)
                    for period in database.all_periods()
                ]

            expected = io.StringIO(newline="")
            writer = csv.DictWriter(
                expected,
                fieldnames=EXPORT_FIELDS,
                quoting=csv.QUOTE_MINIMAL,
            )

            writer.writeheader()
            writer.writerows(rows)

            export_activity(source, destination, "csv")

            self.assertEqual(
                destination.read_bytes(),
                expected.getvalue().encode("utf-8"),
            )

    def test_empty_database_and_failed_export_leave_no_partial_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            missing = root / "missing.db"
            csv_path = export_activity(missing, root / "empty.csv", "csv")
            self.assertEqual(csv_path.read_text(encoding="utf-8").strip(), ",".join(EXPORT_FIELDS))
            self.assertFalse(missing.exists())

            blocker = root / "blocker"
            blocker.write_text("not a directory", encoding="utf-8")
            with self.assertRaises(OSError):
                export_activity(missing, blocker / "export.json", "json")
            self.assertFalse((blocker / "export.json.partial").exists())
            self.assertFalse((blocker / "export.json").exists())

    def test_destination_cannot_replace_the_source_database(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source = self._database(Path(directory))
            with self.assertRaises(ValueError):
                export_activity(source, source, "json")
            with ActivityDatabase(source) as database:
                rows = database.all_periods()
            self.assertEqual(rows[0].application, "notes.exe")
            self.assertTrue(source.read_bytes().startswith(b"SQLite format 3"))

    def test_existing_partial_sibling_is_preserved(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = self._database(root)
            sibling = root / "out.json.partial"
            sibling.write_text("keep this sibling", encoding="utf-8")
            export_activity(source, root / "out.json", "json")
            self.assertEqual(sibling.read_text(encoding="utf-8"), "keep this sibling")
            self.assertTrue((root / "out.json").is_file())

    def test_unsupported_formats_exit_before_touching_the_filesystem(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "activity.db"
            source.write_bytes(b"not a database")
            destination = root / "missing" / "out.csv"
            existing = root / "kept.json"
            existing.write_text("leave me", encoding="utf-8")

            with mock.patch(
                "timetracker.exporting.ActivityDatabase",
                side_effect=AssertionError("database opened"),
            ) as database_type:
                for file_format in ("", "xml"):
                    with self.assertRaises(ValueError) as caught:
                        export_activity(source, destination, file_format)
                    message = str(caught.exception)
                    self.assertIn("csv", message)
                    self.assertIn("json", message)

            database_type.assert_not_called()
            self.assertFalse((root / "missing").exists())
            self.assertEqual(existing.read_text(encoding="utf-8"), "leave me")
            self.assertEqual(source.read_bytes(), b"not a database")
            self.assertEqual(list(root.glob("**/*.tmp")), [])

    def test_mixed_case_csv_and_json_names_are_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = self._database(root)
            csv_path = export_activity(source, root / "out.csv", "CSV")
            json_path = export_activity(source, root / "out.json", "Json")
            self.assertTrue(csv_path.read_text(encoding="utf-8").startswith("application,"))
            self.assertTrue(json_path.read_text(encoding="utf-8").lstrip().startswith("["))

    def test_export_includes_committed_rows_still_in_the_wal(self) -> None:
        start = datetime(2026, 2, 2, 10, 0, tzinfo=timezone.utc)
        idle_start = start + timedelta(minutes=20)
        idle_end = idle_start + timedelta(minutes=5)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "activity.db"
            writer = ActivityDatabase(source)
            try:
                writer.connection.execute("PRAGMA wal_autocheckpoint = 0")
                active_id = writer.create_period(ActivityState("notes.exe", "Fictional notes"), start)
                writer.update_period(active_id, start, idle_start)
                idle_id = writer.create_period(ActivityState("Idle", "Pause", is_idle=True), idle_start)
                writer.update_period(idle_id, idle_start, idle_end)

                wal_path = Path(str(source) + "-wal")
                self.assertGreater(wal_path.stat().st_size, 32)
                main_only = root / "main-only.db"
                main_only.write_bytes(source.read_bytes())
                with closing(sqlite3.connect(main_only)) as isolated:
                    isolated_rows = isolated.execute(
                        "SELECT COUNT(*) FROM sqlite_master WHERE name = 'activity_periods'"
                    ).fetchone()
                    if isolated_rows[0]:
                        committed_in_main = isolated.execute(
                            "SELECT COUNT(*) FROM activity_periods"
                        ).fetchone()[0]
                    else:
                        committed_in_main = 0
                self.assertEqual(committed_in_main, 0)

                csv_path = export_activity(source, root / "out.csv", "csv")
                json_path = export_activity(source, root / "out.json", "json")
                with csv_path.open(encoding="utf-8", newline="") as handle:
                    csv_rows = list(csv.DictReader(handle))
                json_rows = json.loads(json_path.read_text(encoding="utf-8"))
                self.assertEqual(
                    [
                        (
                            row["application"],
                            row["window_title"],
                            row["started_at"],
                            row["ended_at"],
                            row["duration_seconds"],
                            row["is_idle"],
                        )
                        for row in csv_rows
                    ],
                    [
                        (
                            "notes.exe",
                            "Fictional notes",
                            "2026-02-02T10:00:00+00:00",
                            "2026-02-02T10:20:00+00:00",
                            "1200.0",
                            "False",
                        ),
                        (
                            "Idle",
                            "Pause",
                            "2026-02-02T10:20:00+00:00",
                            "2026-02-02T10:25:00+00:00",
                            "300.0",
                            "True",
                        ),
                    ],
                )
                self.assertEqual(
                    [
                        (
                            row["application"],
                            row["window_title"],
                            row["started_at"],
                            row["ended_at"],
                            row["duration_seconds"],
                            row["is_idle"],
                        )
                        for row in json_rows
                    ],
                    [
                        (
                            "notes.exe",
                            "Fictional notes",
                            "2026-02-02T10:00:00+00:00",
                            "2026-02-02T10:20:00+00:00",
                            1200.0,
                            False,
                        ),
                        (
                            "Idle",
                            "Pause",
                            "2026-02-02T10:20:00+00:00",
                            "2026-02-02T10:25:00+00:00",
                            300.0,
                            True,
                        ),
                    ],
                )

                later_id = writer.create_period(
                    ActivityState("calendar.exe", "Fictional calendar"),
                    idle_start + timedelta(minutes=5),
                )
                self.assertGreater(later_id, idle_id)
                self.assertEqual(len(writer.all_periods()), 3)
            finally:
                writer.close()
            self.assertEqual(list(root.glob("**/*.tmp")), [])

    def test_exports_preserve_order_and_values(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "ordering.db"

            periods = [
                (
                    ActivityState("later.exe", "Later"),
                    datetime(2026, 1, 15, 12, 0, tzinfo=timezone.utc),
                    datetime(2026, 1, 15, 12, 10, tzinfo=timezone.utc),
                ),
                (
                    ActivityState("zeta.exe", "Zeta"),
                    datetime(2026, 1, 15, 10, 0, tzinfo=timezone.utc),
                    datetime(2026, 1, 15, 11, 0, tzinfo=timezone.utc),
                ),
                (
                    ActivityState("alpha.exe", "Alpha"),
                    datetime(2026, 1, 15, 10, 0, tzinfo=timezone.utc),
                    datetime(2026, 1, 15, 10, 15, tzinfo=timezone.utc),
                ),
                (
                    ActivityState("Idle", "Early idle", is_idle=True),
                    datetime(2026, 1, 15, 8, 0, tzinfo=timezone.utc),
                    datetime(2026, 1, 15, 8, 5, tzinfo=timezone.utc),
                ),
            ]

            with ActivityDatabase(source) as database:
                for state, start, end in periods:
                    period_id = database.create_period(state, start)
                    database.update_period(period_id, start, end)

            def snapshot() -> list[tuple]:
                with ActivityDatabase(source) as database:
                    return [
                        (
                            period.id,
                            period.application,
                            period.window_title,
                            period.started_at,
                            period.ended_at,
                            period.duration_seconds,
                            period.is_idle,
                        )
                        for period in database.all_periods()
                    ]

            before = snapshot()

            expected = [
                (
                    "Idle",
                    "Early idle",
                    "2026-01-15T08:00:00+00:00",
                    "2026-01-15T08:05:00+00:00",
                    300.0,
                    True,
                ),
                (
                    "zeta.exe",
                    "Zeta",
                    "2026-01-15T10:00:00+00:00",
                    "2026-01-15T11:00:00+00:00",
                    3600.0,
                    False,
                ),
                (
                    "alpha.exe",
                    "Alpha",
                    "2026-01-15T10:00:00+00:00",
                    "2026-01-15T10:15:00+00:00",
                    900.0,
                    False,
                ),
                (
                    "later.exe",
                    "Later",
                    "2026-01-15T12:00:00+00:00",
                    "2026-01-15T12:10:00+00:00",
                    600.0,
                    False,
                ),
            ]

            csv_path = export_activity(source, root / "first.csv", "csv")
            csv_path_again = export_activity(
                source, root / "second.csv", "csv"
            )
            json_path = export_activity(source, root / "first.json", "json")
            json_path_again = export_activity(
                source, root / "second.json", "json"
            )

            def read_csv(path: Path) -> list[dict[str, str]]:
                with path.open(encoding="utf-8", newline="") as handle:
                    reader = csv.DictReader(handle)
                    self.assertEqual(reader.fieldnames, list(EXPORT_FIELDS))
                    return list(reader)

            csv_rows = read_csv(csv_path)
            csv_rows_again = read_csv(csv_path_again)

            json_rows = json.loads(json_path.read_text(encoding="utf-8"))
            json_rows_again = json.loads(
                json_path_again.read_text(encoding="utf-8")
            )

            for rows in (json_rows, json_rows_again):
                for row in rows:
                    self.assertEqual(set(row), set(EXPORT_FIELDS))
                    self.assertIsInstance(row["application"], str)
                    self.assertIsInstance(row["window_title"], str)
                    self.assertIsInstance(row["started_at"], str)
                    self.assertIsInstance(row["ended_at"], str)
                    self.assertIs(type(row["duration_seconds"]), float)
                    self.assertIs(type(row["is_idle"]), bool)

            def logical_rows(rows: list[dict]) -> list[tuple]:
                result = []

                for row in rows:
                    idle_value = row["is_idle"]

                    if isinstance(idle_value, str):
                        if idle_value not in ("True", "False"):
                            self.fail(
                                f"Unexpected CSV is_idle value: {idle_value!r}"
                            )
                        idle_value = idle_value == "True"
                    else:
                        self.assertIs(type(idle_value), bool)

                    result.append(
                        (
                            row["application"],
                            row["window_title"],
                            row["started_at"],
                            row["ended_at"],
                            float(row["duration_seconds"]),
                            idle_value,
                        )
                    )

                return result

            self.assertEqual(logical_rows(csv_rows), expected)
            self.assertEqual(logical_rows(json_rows), expected)

            self.assertEqual(csv_rows, csv_rows_again)
            self.assertEqual(json_rows, json_rows_again)

            self.assertEqual(snapshot(), before)

    def test_hard_link_alias_destination_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = self._database(root)
            source_bytes = source.read_bytes()
            alias = root / "alias.db"
            try:
                os.link(source, alias)
            except OSError as exc:
                self.skipTest(f"hard link is not supported here: {exc}")
            alias_bytes = alias.read_bytes()

            with mock.patch("timetracker.exporting.tempfile.mkstemp") as mkstemp:
                with self.assertRaises(ValueError) as caught:
                    export_activity(source, alias, "json")
                mkstemp.assert_not_called()
            self.assertIn("different file", str(caught.exception))
            self.assertEqual(source.read_bytes(), source_bytes)
            self.assertEqual(alias.read_bytes(), alias_bytes)
            self.assertEqual(list(root.glob("**/*.tmp")), [])
            with ActivityDatabase(source) as database:
                self.assertEqual(database.all_periods()[0].application, "notes.exe")

            destination = root / "out.json"
            export_activity(source, destination, "json")
            self.assertTrue(destination.is_file())
            self.assertEqual(source.read_bytes(), source_bytes)
            self.assertEqual(alias.read_bytes(), alias_bytes)


if __name__ == "__main__":
    unittest.main()
