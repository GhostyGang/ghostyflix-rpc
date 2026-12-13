import os
import queue
import tempfile
import unittest
from unittest.mock import Mock

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ['APPDATA'] = tempfile.mkdtemp(prefix='ghostyflix-test-')

from PySide6.QtGui import QCloseEvent  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from ghostyflix_rpc.settings import Settings  # noqa: E402
from ghostyflix_rpc.ui.main_window import MainWindow  # noqa: E402
from ghostyflix_rpc.ui.theme import stylesheet  # noqa: E402


class StubService:
    def __init__(self) -> None:
        self.events: queue.Queue = queue.Queue()
        self.calls: list[str] = []

    def start(self) -> None: ...
    def close(self) -> None: self.calls.append('close')
    def update_settings(self, _settings) -> None: self.calls.append('update_settings')
    def __getattr__(self, name):
        return lambda *a, **k: self.calls.append(name)


APP = QApplication.instance() or QApplication([])
APP.setStyleSheet(stylesheet())


def make_window(**settings) -> tuple[MainWindow, StubService]:
    service = StubService()
    return MainWindow(Settings(**settings), service), service


class WindowCloseTests(unittest.TestCase):
    def test_close_hides_to_tray_when_enabled(self) -> None:
        window, service = make_window(close_to_tray=True)
        window._tray = Mock()
        window.hide_to_tray = Mock()
        event = QCloseEvent()
        window.closeEvent(event)
        self.assertFalse(event.isAccepted())
        window.hide_to_tray.assert_called_once_with()
        self.assertNotIn('close', service.calls)

    def test_close_exits_when_tray_behavior_is_disabled(self) -> None:
        window, service = make_window(close_to_tray=False)
        window._tray = Mock()
        window.hide_to_tray = Mock()
        event = QCloseEvent()
        window.closeEvent(event)
        self.assertTrue(event.isAccepted())
        window.hide_to_tray.assert_not_called()
        self.assertIn('close', service.calls)

    def test_close_exits_when_no_tray_exists(self) -> None:
        window, service = make_window(close_to_tray=True)
        window._tray = None
        event = QCloseEvent()
        window.closeEvent(event)
        self.assertTrue(event.isAccepted())
        self.assertIn('close', service.calls)


if __name__ == '__main__':
    unittest.main()
