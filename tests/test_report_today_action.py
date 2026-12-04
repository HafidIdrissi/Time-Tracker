from __future__ import annotations

import queue
import sys
import unittest
from datetime import date
from unittest import mock

sys.modules.setdefault("tkinter", mock.MagicMock())
sys.modules.setdefault("tkinter.ttk", sys.modules["tkinter"].ttk)
sys.modules.setdefault("tkinter.messagebox", sys.modules["tkinter"].messagebox)
sys.modules.setdefault("tkinter.filedialog", sys.modules["tkinter"].filedialog)

import windows_app
from tests.test_report_progress import FakeStringVar, FakeWidget


class TestReportTodayAction(unittest.TestCase):
    def setUp(self) -> None:
        app_cls = None
        for obj in vars(windows_app).values():
            if isinstance(obj, type) and hasattr(obj, "set_report_date_today"):
                app_cls = obj
                break
        assert app_cls is not None

        self.app = app_cls.__new__(app_cls)
        self.app.report_date = FakeStringVar("2026-10-01")
        self.app.report_status_text = FakeStringVar("")
        self.app.report_output_path = None
        self.app.report_button = FakeWidget()
        self.app.report_copy_button = FakeWidget()
        self.app.report_copy_button.configure(state="disabled")
        self.app.report_date_entry = FakeWidget()
        self.app.report_today_button = FakeWidget()
        self.app.messages = queue.Queue()
        self.app.closing = True
        self.app.root = mock.Mock()

    def test_set_report_date_today_click_across_midnight(self) -> None:
        self.app.report_date.set("2026-10-01")
        with mock.patch.object(windows_app, "date") as mock_date:
            mock_date.today.return_value = date(2026, 12, 3)
            self.app.set_report_date_today()
            self.assertEqual(self.app.report_date.get(), "2026-12-03")

            mock_date.today.return_value = date(2026, 12, 4)
            self.app.set_report_date_today()
            self.assertEqual(self.app.report_date.get(), "2026-12-04")

    def test_today_action_keyboard_focus_and_access(self) -> None:
        try:
            takefocus = self.app.report_today_button.cget("takefocus")
        except KeyError:
            takefocus = None
        self.assertNotIn(takefocus, (False, 0, "0"))

        with mock.patch.object(windows_app, "date") as mock_date:
            mock_date.today.return_value = date(2026, 12, 3)
            self.app.set_report_date_today()
        self.assertEqual(self.app.report_date.get(), "2026-12-03")

    def test_set_report_date_today_not_start_report_worker(self) -> None:
        self.app._report_worker = mock.Mock()
        with (
            mock.patch.object(windows_app, "date") as mock_date,
            mock.patch.object(windows_app.threading, "Thread") as mock_thread,
        ):
            mock_date.today.return_value = date(2026, 12, 3)
            self.app.set_report_date_today()

        mock_thread.assert_not_called()
        self.app._report_worker.assert_not_called()
        self.assertEqual(self.app.report_status_text.get(), "")

if __name__ == "__main__":
    unittest.main()
