from __future__ import annotations

import importlib
import subprocess
import sys
import textwrap
import unittest
from datetime import date
from unittest import mock

def _check_tkinter_available() -> bool:
    try:
        import _tkinter
        import tkinter
        import tkinter.ttk
        import tkinter.messagebox
        import tkinter.filedialog
        return True
    except ImportError:
        return False

has_tkinter = _check_tkinter_available()

class TestReportTodayAction(unittest.TestCase):
    def setUp(self) -> None:
        if not has_tkinter:
            tk_mock = mock.MagicMock()
            patcher = mock.patch.dict(
                sys.modules,
                {
                    "tkinter": tk_mock,
                    "tkinter.ttk": tk_mock.ttk,
                    "tkinter.messagebox": tk_mock.messagebox,
                    "tkinter.filedialog": tk_mock.filedialog,
                },
            )
            patcher.start()
            self.addCleanup(patcher.stop)

        previous_windows_app = sys.modules.pop("windows_app", None)

        def restore_windows_app() -> None:
            sys.modules.pop("windows_app", None)
            if previous_windows_app is not None:
                sys.modules["windows_app"] = previous_windows_app

        self.addCleanup(restore_windows_app)

        from tests.test_report_progress import FakeStringVar

        self.windows_app = importlib.import_module("windows_app")
        self.app = self.windows_app.TimeTrackerApp.__new__(self.windows_app.TimeTrackerApp)

        self.app.report_date = FakeStringVar("2026-10-01")
        self.app.report_status_text = FakeStringVar("")


    def test_set_report_date_today_click_across_midnight(self) -> None:
        with mock.patch.object(self.windows_app, "date") as mock_date:
            mock_date.today.return_value = date(2026, 12, 3)
            self.app.set_report_date_today()
            self.assertEqual(self.app.report_date.get(), "2026-12-03")

            mock_date.today.return_value = date(2026, 12, 4)
            self.app.set_report_date_today()
            self.assertEqual(self.app.report_date.get(), "2026-12-04")

    def test_set_report_date_today_not_start_report_worker(self) -> None:
        self.app._report_worker = mock.Mock()
        with (
            mock.patch.object(self.windows_app, "date") as mock_date,
            mock.patch.object(self.windows_app.threading, "Thread") as mock_thread,
        ):
            mock_date.today.return_value = date(2026, 12, 3)
            self.app.set_report_date_today()

        self.assertEqual(self.app.report_date.get(), "2026-12-03")
        mock_thread.assert_not_called()
        self.app._report_worker.assert_not_called()
        self.assertEqual(self.app.report_status_text.get(), "")

class TestIsolation(unittest.TestCase):
    @unittest.skipIf(not has_tkinter, "Real tkinter not available")
    def test_isolation(self) -> None:
        code = textwrap.dedent("""
            import tests.test_report_today_action as t
            import unittest
            suite = unittest.defaultTestLoader.loadTestsFromTestCase(t.TestReportTodayAction)
            res = unittest.TextTestRunner().run(suite)
            assert res.wasSuccessful(), 'TestReportTodayAction failed'
            import tkinter
            import tkinter.ttk
            import tkinter.messagebox
            import tkinter.filedialog
            from unittest.mock import MagicMock
            assert not isinstance(tkinter,MagicMock)
            assert not isinstance(tkinter.ttk,MagicMock)
            assert not isinstance(tkinter.messagebox,MagicMock)
            assert not isinstance(tkinter.filedialog,MagicMock)
        """
        )

        result = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(
            result.returncode,
            0,
            msg=f"Subprocess Failed: \n{result.stdout}\n{result.stderr}",
        )

    @unittest.skipIf(has_tkinter, "Real tkinter is available")
    def test_headless_isolation(self) -> None:
        code = textwrap.dedent("""
            import sys
            import unittest
            import tests.test_report_today_action as t
            suite = unittest.defaultTestLoader.loadTestsFromTestCase(t.TestReportTodayAction)
            res = unittest.TextTestRunner().run(suite)
            assert res.wasSuccessful(), 'TestReportTodayAction failed'
            for mod in ('tkinter', 'tkinter.ttk', 'tkinter.messagebox', 'tkinter.filedialog'):
                assert mod not in sys.modules, f'{mod} leaked into sys.modules'
        """
        )

        result = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(
            result.returncode,
            0,
            msg=f"Subprocess Failed: \n{result.stdout}\n{result.stderr}",
        )

if __name__ == "__main__":
    unittest.main()
