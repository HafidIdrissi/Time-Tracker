from __future__ import annotations

import sqlite3
import sys
import unittest
from datetime import timedelta
from unittest import mock

sys.modules.setdefault("tkinter", mock.MagicMock())
sys.modules.setdefault("tkinter.ttk", sys.modules["tkinter"].ttk)
sys.modules.setdefault("tkinter.messagebox", sys.modules["tkinter"].messagebox)
sys.modules.setdefault("tkinter.filedialog", sys.modules["tkinter"].filedialog)

import windows_app
from timetracker.reporting import format_duration, local_midnight
from datetime import date


class SummaryErrorTests(unittest.TestCase):
    def _app(self) -> windows_app.TimeTrackerApp:
        app = windows_app.TimeTrackerApp.__new__(windows_app.TimeTrackerApp)
        app.closing = True
        for name in (
            "active_text",
            "idle_text",
            "app_count_text",
            "period_count_text",
        ):
            setattr(app, name, mock.Mock())
        app._show_recent_periods = mock.Mock()
        app.root = mock.Mock()
        return app

    def test_failed_summary_read_clears_stale_totals_and_recovers(self) -> None:
        app = self._app()
        database_path = mock.Mock()
        database_path.exists.return_value = True
        start = local_midnight(date.today())
        active = mock.Mock(
            started_at=start + timedelta(hours=1),
            ended_at=start + timedelta(hours=2),
            is_idle=False,
            application="editor",
        )
        idle = mock.Mock(
            started_at=start + timedelta(hours=2),
            ended_at=start + timedelta(hours=2, minutes=30),
            is_idle=True,
            application="idle",
        )
        recent = [active, idle]

        # Populate the dashboard with a successful read first.
        populated = mock.MagicMock()
        populated.__enter__.return_value = populated
        populated.periods_between.return_value = [active, idle]
        populated.recent_periods.return_value = recent
        with (
            mock.patch.object(windows_app, "DATABASE_PATH", database_path),
            mock.patch.object(windows_app, "ActivityDatabase", return_value=populated),
        ):
            app._refresh_summary()
        app.active_text.set.assert_called_with(format_duration(3600))
        app.idle_text.set.assert_called_with(format_duration(1800))
        app.app_count_text.set.assert_called_with("1")
        app.period_count_text.set.assert_called_with("2")
        app._show_recent_periods.assert_called_with(recent)

        # A failing read after populated values must replace every total.
        app.active_text.reset_mock()
        app.idle_text.reset_mock()
        app.app_count_text.reset_mock()
        app.period_count_text.reset_mock()
        app._show_recent_periods.reset_mock()
        with (
            mock.patch.object(windows_app, "DATABASE_PATH", database_path),
            mock.patch.object(
                windows_app,
                "ActivityDatabase",
                side_effect=sqlite3.OperationalError("database is locked"),
            ),
        ):
            app._refresh_summary()
        app.active_text.set.assert_called_with("—")
        app.idle_text.set.assert_called_with("—")
        app.app_count_text.set.assert_called_with("—")
        app.period_count_text.set.assert_called_with("—")
        app._show_recent_periods.assert_called_with([])

        # The next successful read restores the normal values.
        empty = mock.MagicMock()
        empty.__enter__.return_value = empty
        empty.periods_between.return_value = []
        empty.recent_periods.return_value = []
        with (
            mock.patch.object(windows_app, "DATABASE_PATH", database_path),
            mock.patch.object(windows_app, "ActivityDatabase", return_value=empty),
        ):
            app._refresh_summary()
        app.active_text.set.assert_called_with("0 min")
        app.idle_text.set.assert_called_with("0 min")
        app.app_count_text.set.assert_called_with("0")
        app.period_count_text.set.assert_called_with("0")


if __name__ == "__main__":
    unittest.main()
