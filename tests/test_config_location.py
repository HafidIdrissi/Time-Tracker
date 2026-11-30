from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

_GUI_MODULE_NAMES = (
    "tkinter",
    "tkinter.ttk",
    "tkinter.messagebox",
    "tkinter.filedialog",
)


def _import_windows_app():
    """Import windows_app without leaving fake tkinter modules in sys.modules."""

    previous = {name: sys.modules.get(name) for name in _GUI_MODULE_NAMES}
    installed_stubs = False
    try:
        try:
            import tkinter  # noqa: F401
        except ModuleNotFoundError:
            installed_stubs = True
            stub = mock.MagicMock()
            sys.modules["tkinter"] = stub
            sys.modules["tkinter.ttk"] = stub.ttk
            sys.modules["tkinter.messagebox"] = stub.messagebox
            sys.modules["tkinter.filedialog"] = stub.filedialog
        import windows_app as module
    finally:
        if installed_stubs:
            for name, prior in previous.items():
                if prior is None:
                    sys.modules.pop(name, None)
                else:
                    sys.modules[name] = prior
    return module


windows_app = _import_windows_app()


class ConfigurationPathTests(unittest.TestCase):
    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory(prefix="time-tracker-config-")
        self.addCleanup(self.directory.cleanup)
        self.base = Path(self.directory.name)
        patch = mock.patch.object(windows_app, "APP_DIRECTORY", self.base)
        patch.start()
        self.addCleanup(patch.stop)
        self.app = windows_app.TimeTrackerApp.__new__(windows_app.TimeTrackerApp)

    def test_personal_config_is_selected_first(self) -> None:
        personal = self.base / "config.json"
        personal.write_text(
            json.dumps(
                {
                    "categories": [
                        {"name": "Work", "color": "#112233", "keywords": ["notes"]}
                    ]
                }
            ),
            encoding="utf-8",
        )
        example = self.base / "config.example.json"
        example.write_text('{"categories": []}', encoding="utf-8")
        before_personal = personal.read_bytes()
        before_example = example.read_bytes()

        selected = self.app._configuration_path()

        self.assertEqual(selected, personal)
        self.assertEqual(personal.read_bytes(), before_personal)
        self.assertEqual(example.read_bytes(), before_example)

    def test_local_example_is_selected_when_personal_is_absent(self) -> None:
        example = self.base / "config.example.json"
        example.write_text(
            json.dumps(
                {
                    "categories": [
                        {"name": "Leisure", "color": "#445566", "keywords": ["video"]}
                    ]
                }
            ),
            encoding="utf-8",
        )
        before = example.read_bytes()
        selected = self.app._configuration_path()
        self.assertEqual(selected, example)
        self.assertEqual(example.read_bytes(), before)

    def test_bundled_example_is_selected_when_no_local_file_exists(self) -> None:
        bundled = Path(self.directory.name) / "bundled" / "config.example.json"
        bundled.parent.mkdir()
        bundled.write_text(
            '{"categories": [{"name": "Bundled", "color": "#010101", "keywords": ["x"]}]}',
            encoding="utf-8",
        )
        with mock.patch.object(windows_app, "bundled_resource", return_value=bundled) as resolver:
            selected = self.app._configuration_path()
        resolver.assert_called_once_with("config.example.json")
        self.assertEqual(selected, bundled)
        self.assertFalse((self.base / "config.json").exists())
        self.assertFalse((self.base / "config.example.json").exists())

    def test_invalid_personal_config_is_still_selected(self) -> None:
        personal = self.base / "config.json"
        personal.write_text("{not-json", encoding="utf-8")
        example = self.base / "config.example.json"
        example.write_text(
            json.dumps(
                {
                    "categories": [
                        {"name": "Work", "color": "#112233", "keywords": ["notes"]}
                    ]
                }
            ),
            encoding="utf-8",
        )
        before_personal = personal.read_bytes()
        before_example = example.read_bytes()

        selected = self.app._configuration_path()

        self.assertEqual(selected, personal)
        self.assertEqual(personal.read_bytes(), before_personal)
        self.assertEqual(example.read_bytes(), before_example)

    def test_importing_this_module_does_not_leave_fake_gui_modules(self) -> None:
        repository = Path(__file__).resolve().parents[1]
        completed = subprocess.run(
            [
                sys.executable,
                "-c",
                "\n".join(
                    [
                        "import importlib",
                        "import sys",
                        "from unittest import mock",
                        "importlib.import_module('tests.test_config_location')",
                        "module = sys.modules.get('tkinter')",
                        "assert module is None or not isinstance(module, mock.MagicMock)",
                        "try:",
                        "    loaded = importlib.import_module('tkinter')",
                        "except ModuleNotFoundError:",
                        "    pass",
                        "else:",
                        "    assert not isinstance(loaded, mock.MagicMock)",
                        "    assert getattr(loaded, '__file__', None)",
                    ]
                ),
            ],
            cwd=repository,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr or completed.stdout)


if __name__ == "__main__":
    unittest.main()
