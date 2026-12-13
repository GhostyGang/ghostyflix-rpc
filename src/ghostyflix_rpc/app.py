from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler

from PySide6.QtCore import QLockFile, Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from . import APP_NAME
from .settings import Settings, settings_directory
from .ui.main_window import MainWindow
from .ui.theme import stylesheet


def configure_logging() -> None:
    directory = settings_directory()
    directory.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(directory / 'ghostyflix_rpc.log', maxBytes=4_000_000, backupCount=2, encoding='utf-8')
    level = getattr(logging, Settings.load().log_level, logging.INFO)
    logging.basicConfig(level=level, handlers=[handler], format='%(asctime)s %(levelname)s %(message)s')


def run() -> None:
    configure_logging()
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setQuitOnLastWindowClosed(False)
    app.setStyleSheet(stylesheet())
    font = QFont('Segoe UI Variable Text')
    font.setPixelSize(13)
    app.setFont(font)

    lock = QLockFile(str(settings_directory() / 'ghostyflix_rpc.lock'))
    lock.setStaleLockTime(0)
    if not lock.tryLock(100):
        logging.info('Another GhostyFlix RPC instance is already running; exiting.')
        return

    window = MainWindow()
    if window.settings.start_minimized:
        window.hide_to_tray()
    else:
        window.show()
    code = app.exec()
    lock.unlock()
    sys.exit(code)


if __name__ == '__main__':
    run()
