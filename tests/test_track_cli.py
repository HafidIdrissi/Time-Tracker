from __future__ import annotations

import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

import track


class TrackCliTests(unittest.TestCase):
    def test_defaults_and_custom_values_reach_the_tracker(self) -> None:
        cases = [
            (["track.py"], Path("data/activity.db"), 5.0, 180.0),
            (
                ["track.py", "--interval", "2", "--idle-after", "30", "--database", "demo/activity.db"],
                Path("demo/activity.db"),
                2.0,
                30.0,
            ),
            (
                ["track.py", "--interval", "0.5", "--idle-after", "0.25"],
                Path("data/activity.db"),
                0.5,
                0.25,
            ),
        ]
        for argv, database_path, interval, idle_after in cases:
            with self.subTest(argv=argv):
                database = mock.MagicMock()
                with (
                    mock.patch("sys.argv", argv),
                    mock.patch("track.WindowsActivityProvider") as provider,
                    mock.patch("track.ActivityDatabase", return_value=database) as database_cls,
                    mock.patch("track.ActivityTracker") as tracker_cls,
                ):
                    self.assertEqual(track.main(), 0)
                provider.assert_called_once_with()
                database_cls.assert_called_once_with(database_path)
                self.assertEqual(tracker_cls.call_args.kwargs["poll_interval"], interval)
                self.assertEqual(tracker_cls.call_args.kwargs["idle_threshold"], idle_after)
                self.assertIs(tracker_cls.call_args.kwargs["database"], database.__enter__.return_value)
                tracker_cls.return_value.run.assert_called_once_with()
                database.__exit__.assert_called_once()

    def test_provider_runtime_error_exits_before_opening_a_database(self) -> None:
        with (
            mock.patch("sys.argv", ["track.py", "--database", "unused/activity.db"]),
            mock.patch("track.WindowsActivityProvider", side_effect=RuntimeError("Windows only")),
            mock.patch("track.ActivityDatabase") as database_cls,
        ):
            self.assertEqual(track.main(), 1)
        database_cls.assert_not_called()

    def test_invalid_settings_exit_before_constructing_dependencies(self) -> None:
        for option in ("--interval", "--idle-after"):
            for value in ("nan", "inf", "-inf", "0", "-1"):
                with self.subTest(option=option, value=value):
                    with (
                        mock.patch("sys.argv", ["track.py", f"{option}={value}"]),
                        mock.patch("track.WindowsActivityProvider") as provider,
                        mock.patch("track.ActivityDatabase") as database_cls,
                        mock.patch("track.ActivityTracker") as tracker_cls,
                        self.assertLogs(level="ERROR") as logs,
                    ):
                        self.assertEqual(track.main(), 1)

                    provider.assert_not_called()
                    database_cls.assert_not_called()
                    tracker_cls.assert_not_called()
                    self.assertIn(
                        f"{option} must be finite and greater than zero",
                        "\n".join(logs.output),
                    )

    def test_duration_schedules_a_stop_and_cancels_it_on_exit(self) -> None:
        database = mock.MagicMock()
        tracker = mock.Mock()
        with (
            mock.patch("sys.argv", ["track.py", "--duration", "2.5"]),
            mock.patch("track.WindowsActivityProvider"),
            mock.patch("track.ActivityDatabase", return_value=database),
            mock.patch("track.ActivityTracker", return_value=tracker),
            mock.patch("track.threading.Timer") as timer_cls,
        ):
            self.assertEqual(track.main(), 0)
        timer_cls.assert_called_once_with(2.5, tracker.stop)
        timer = timer_cls.return_value
        self.assertTrue(timer.daemon)
        timer.start.assert_called_once_with()
        timer.cancel.assert_called_once_with()
        tracker.run.assert_called_once_with()
        database.__exit__.assert_called_once()

    def test_omitted_duration_does_not_schedule_a_stop(self) -> None:
        with (
            mock.patch("sys.argv", ["track.py"]),
            mock.patch("track.WindowsActivityProvider"),
            mock.patch("track.ActivityDatabase"),
            mock.patch("track.ActivityTracker"),
            mock.patch("track.threading.Timer") as timer_cls,
        ):
            self.assertEqual(track.main(), 0)
        timer_cls.assert_not_called()

    def test_invalid_duration_exits_before_constructing_dependencies(self) -> None:
        for value in ("nan", "inf", "-inf", "0", "-1"):
            with self.subTest(value=value):
                with (
                    mock.patch("sys.argv", ["track.py", f"--duration={value}"]),
                    mock.patch("track.WindowsActivityProvider") as provider,
                    mock.patch("track.ActivityDatabase") as database_cls,
                    mock.patch("track.ActivityTracker") as tracker_cls,
                    self.assertLogs(level="ERROR") as logs,
                ):
                    self.assertEqual(track.main(), 1)
                provider.assert_not_called()
                database_cls.assert_not_called()
                tracker_cls.assert_not_called()
                self.assertIn("--duration must be finite and greater than zero", "\n".join(logs.output))

    def test_duration_above_timer_limit_is_rejected(self) -> None:
        value = f"{threading.TIMEOUT_MAX * 2:g}"
        with (
            mock.patch("sys.argv", ["track.py", f"--duration={value}"]),
            mock.patch("track.WindowsActivityProvider") as provider,
            mock.patch("track.ActivityDatabase") as database_cls,
            mock.patch("track.ActivityTracker") as tracker_cls,
            self.assertLogs(level="ERROR") as logs,
        ):
            self.assertEqual(track.main(), 1)
        provider.assert_not_called()
        database_cls.assert_not_called()
        tracker_cls.assert_not_called()
        self.assertIn("--duration must be at most", "\n".join(logs.output))

    def test_duration_stops_a_running_tracker_with_a_real_timer(self) -> None:
        stopped = threading.Event()
        tracker = mock.Mock()
        tracker.stop.side_effect = stopped.set
        tracker.run.side_effect = lambda: self.assertTrue(stopped.wait(5), "deadline did not stop the tracker")
        with (
            mock.patch("sys.argv", ["track.py", "--duration", "0.01"]),
            mock.patch("track.WindowsActivityProvider"),
            mock.patch("track.ActivityDatabase"),
            mock.patch("track.ActivityTracker", return_value=tracker),
        ):
            self.assertEqual(track.main(), 0)
        tracker.stop.assert_called_once_with()

    def test_ctrl_c_with_duration_stops_once_and_cancels_the_deadline(self) -> None:
        database = mock.MagicMock()
        tracker = mock.Mock()
        tracker.run.side_effect = KeyboardInterrupt
        with (
            mock.patch("sys.argv", ["track.py", "--duration", "300"]),
            mock.patch("track.WindowsActivityProvider"),
            mock.patch("track.ActivityDatabase", return_value=database),
            mock.patch("track.ActivityTracker", return_value=tracker),
            mock.patch("track.threading.Timer") as timer_cls,
        ):
            self.assertEqual(track.main(), 0)
        tracker.stop.assert_called_once_with()
        timer_cls.return_value.cancel.assert_called_once_with()
        database.__exit__.assert_called_once()

    def test_error_with_duration_cancels_the_deadline_and_closes_the_database(self) -> None:
        database = mock.MagicMock()
        tracker = mock.Mock()
        tracker.run.side_effect = RuntimeError("capture failed")
        with (
            mock.patch("sys.argv", ["track.py", "--duration", "300"]),
            mock.patch("track.WindowsActivityProvider"),
            mock.patch("track.ActivityDatabase", return_value=database),
            mock.patch("track.ActivityTracker", return_value=tracker),
            mock.patch("track.threading.Timer") as timer_cls,
            self.assertLogs(level="ERROR") as logs,
        ):
            self.assertEqual(track.main(), 1)
        timer_cls.return_value.cancel.assert_called_once_with()
        database.__exit__.assert_called_once()
        self.assertIn("capture failed", "\n".join(logs.output))

    def test_database_failure_logs_a_concise_error_and_exits_nonzero(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            # A directory cannot be opened as a SQLite database file.
            with (
                mock.patch("sys.argv", ["track.py", "--database", directory]),
                mock.patch("track.WindowsActivityProvider"),
                mock.patch("track.ActivityTracker") as tracker_cls,
                self.assertLogs(level="ERROR") as logs,
            ):
                self.assertEqual(track.main(), 1)
        tracker_cls.assert_not_called()
        self.assertIn("unable to open database file", "\n".join(logs.output))

    def test_keyboard_interrupt_stops_the_tracker_and_closes_the_database(self) -> None:
        database = mock.MagicMock()
        tracker = mock.Mock()
        tracker.run.side_effect = KeyboardInterrupt
        with (
            mock.patch("sys.argv", ["track.py"]),
            mock.patch("track.WindowsActivityProvider"),
            mock.patch("track.ActivityDatabase", return_value=database),
            mock.patch("track.ActivityTracker", return_value=tracker),
        ):
            self.assertEqual(track.main(), 0)
        tracker.stop.assert_called_once_with()
        database.__exit__.assert_called_once()


if __name__ == "__main__":
    unittest.main()
