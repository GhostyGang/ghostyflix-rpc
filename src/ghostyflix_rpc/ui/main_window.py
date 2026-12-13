from __future__ import annotations

import logging
import os
import queue
import sys
import threading
import webbrowser
from pathlib import Path
from typing import Any

from PySide6.QtCore import QTimer, Qt, QUrl
from PySide6.QtGui import QAction, QDesktopServices, QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QHBoxLayout, QLabel, QMainWindow, QMenu, QMessageBox,
    QStackedWidget, QSystemTrayIcon, QVBoxLayout, QWidget,
)

from .. import APP_NAME, __version__
from ..service import PlaybackService
from ..settings import Settings, settings_directory
from ..updates import Release, download_release, find_release, is_newer, launch_replacement, open_release_page
from .pages import (
    ActivityPage, ArtworkPage, ConnectPage, LibrariesPage, NowPlayingPage, SettingsPage,
)
from .theme import C, resource_path
from .widgets import StatusDot, button, label


class MainWindow(QMainWindow):
    def __init__(self, settings: Settings | None = None, service: PlaybackService | None = None) -> None:
        super().__init__()
        self.settings = settings or Settings.load()
        self.service = service or PlaybackService(self.settings)
        self.events = self.service.events
        self._latest_release: Release | None = None
        self._update_busy = False
        self._quitting = False
        self.setWindowTitle(APP_NAME)
        self.resize(1100, 740)
        self.setMinimumSize(960, 660)
        icon_path = resource_path('assets', 'logo.png')
        self._icon = QIcon(str(icon_path))
        self.setWindowIcon(self._icon)

        root = QWidget()
        root.setObjectName('root')
        self.setCentralWidget(root)
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(self._build_sidebar())

        right = QVBoxLayout()
        right.setSpacing(0)
        self.pages = QStackedWidget()
        self.now = NowPlayingPage(self)
        self.connect_page = ConnectPage(self)
        self.activity = ActivityPage(self)
        self.artwork = ArtworkPage(self)
        self.libraries = LibrariesPage(self)
        self.settings_page = SettingsPage(self)
        self._page_list = [
            ('Now Playing', self.now), ('Connect', self.connect_page), ('Activity', self.activity),
            ('Artwork', self.artwork), ('Libraries', self.libraries), ('Settings', self.settings_page),
        ]
        for _name, page in self._page_list:
            self.pages.addWidget(page)
        right.addWidget(self.pages, 1)
        self.status = QLabel('Ready.')
        self.status.setObjectName('hint')
        self.status.setContentsMargins(36, 9, 36, 9)
        self.status.setStyleSheet(f'border-top: 1px solid {C["edge"]}; background: {C["sidebar"]}; color: {C["muted"]};')
        right.addWidget(self.status)
        outer.addLayout(right, 1)
        self._select(1 if not self.settings.jellyfin_token else 0)

        self._tray: QSystemTrayIcon | None = None
        self._build_tray()

        self._pump = QTimer(self)
        self._pump.timeout.connect(self._drain_events)
        self._pump.start(120)
        self._clock = QTimer(self)
        self._clock.timeout.connect(self.now.tick)
        self._clock.start(500)
        self.service.start()
        if self.settings.automatic_updates:
            QTimer.singleShot(4000, lambda: self.check_updates(silent=True))

    # ---- layout
    def _build_sidebar(self) -> QWidget:
        side = QWidget()
        side.setObjectName('sidebar')
        side.setFixedWidth(232)
        col = QVBoxLayout(side)
        col.setContentsMargins(16, 24, 16, 16)
        col.setSpacing(4)
        head = QHBoxLayout()
        head.setSpacing(12)
        mark = QLabel()
        pix = QPixmap(str(resource_path('assets', 'logo.png')))
        if not pix.isNull():
            mark.setPixmap(pix.scaled(46, 46, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        head.addWidget(mark)
        names = QVBoxLayout()
        names.setSpacing(0)
        title = QLabel('GhostyFlix')
        title.setStyleSheet('font-size: 18px; font-weight: 800;')
        sub = QLabel('RICH PRESENCE')
        sub.setStyleSheet(f'font-size: 10px; font-weight: 700; letter-spacing: 2px; color: {C["orange"]};')
        names.addWidget(title)
        names.addWidget(sub)
        head.addLayout(names)
        head.addStretch(1)
        col.addLayout(head)
        col.addSpacing(26)

        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)
        self._nav_buttons = []
        for index, name in enumerate(('Now Playing', 'Connect', 'Activity', 'Artwork', 'Libraries', 'Settings')):
            b = button(name)
            b.setObjectName('nav')
            b.setCheckable(True)
            b.clicked.connect(lambda _=False, i=index: self._select(i))
            self._nav_group.addButton(b)
            self._nav_buttons.append(b)
            col.addWidget(b)
        col.addStretch(1)

        for attr, name in (('jf', 'Jellyfin'), ('dc', 'Discord')):
            row = QHBoxLayout()
            row.setContentsMargins(6, 4, 6, 4)
            dot = StatusDot()
            text = QLabel(f'{name}  ·  Not connected')
            text.setStyleSheet(f'color: {C["muted"]}; font-size: 12px;')
            row.addWidget(dot)
            row.addWidget(text, 1)
            col.addLayout(row)
            setattr(self, f'{attr}_dot', dot)
            setattr(self, f'{attr}_text', text)
        ver = QLabel(f'v{__version__}')
        ver.setStyleSheet(f'color: {C["dim"]}; font-size: 11px; padding: 8px 6px 0 6px;')
        col.addWidget(ver)
        return side

    def _select(self, index: int) -> None:
        self.pages.setCurrentIndex(index)
        self._nav_buttons[index].setChecked(True)
        self._page_list[index][1].on_show()

    # ---- helpers used by pages
    def set_status(self, text: str) -> None:
        self.status.setText(text[:180])

    def update_settings(self, **values: Any) -> None:
        for key, value in values.items():
            setattr(self.settings, key, value)
        self.settings.save()
        self.service.update_settings(self.settings)
        if 'show_playback_badge' in values or 'badge_color' in values:
            self.now.refresh_badge()

    def open_url(self, url: str) -> None:
        webbrowser.open(url)

    def open_data_folder(self) -> None:
        folder = settings_directory()
        folder.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    # ---- engine events
    def _drain_events(self) -> None:
        try:
            while True:
                self._handle(self.events.get_nowait())
        except queue.Empty:
            pass

    def _set_jf(self, text: str, color: str) -> None:
        self.jf_dot.set_color(color)
        self.jf_text.setText(f'Jellyfin  ·  {text}')

    def _set_dc(self, text: str, color: str) -> None:
        self.dc_dot.set_color(color)
        self.dc_text.setText(f'Discord  ·  {text}')

    def _handle(self, event: dict[str, Any]) -> None:
        kind = event.get('type')
        if kind == 'status':
            self.set_status(str(event.get('text') or ''))
        elif kind == 'error':
            text = str(event.get('text') or 'Something went wrong.')
            self.set_status(text)
            logging.warning('Service error: %s', text[:300])
        elif kind == 'quick_error':
            text = str(event.get('text') or 'Quick Connect could not complete. Try again or use an API key.')
            self.connect_page.on_quick_error(text, bool(event.get('preserve_code')))
            self.set_status(text)
            logging.warning('Quick Connect failed: %s', text[:300])
        elif kind == 'quick_code':
            self.connect_page.on_quick_code(str(event.get('code') or ''))
            self.set_status('Code ready · approve it from a signed-in Jellyfin device.')
        elif kind == 'connected':
            name = str(event.get('name') or 'Jellyfin')
            self.connect_page.set_connected(True, name, str(event.get('server') or ''))
            self._set_jf(name, C['green'])
            self.set_status(f'Connected to {event.get("server") or "Jellyfin"}.')
        elif kind == 'disconnected':
            self.connect_page.set_connected(False)
            self._set_jf('Not connected', C['dim'])
            self.set_status('Disconnected from Jellyfin.')
        elif kind == 'playback':
            if event.get('browser') and event.get('media') is None:
                page, title, item_id = event['browser']
                self.now.render_browser(
                    page, title, item_id, str(event.get('server_name') or 'Jellyfin'),
                    event.get('browser_media'), str(event.get('browser_poster') or ''),
                    event.get('browser_preview_art'),
                )
            else:
                self.now.render_playback(event.get('media'), str(event.get('poster') or ''), event.get('preview_art'))
        elif kind == 'poster_bytes':
            self.now.set_art_bytes(str(event.get('url') or ''), event.get('data'))
        elif kind == 'libraries':
            self.libraries.show_libraries(event.get('items') or [])
            self.set_status('Choose the libraries that can appear in Discord.')
        elif kind == 'presence':
            if event.get('active'):
                self._set_jf('Activity live', C['green'])
            elif self.settings.jellyfin_token:
                self._set_jf(self.settings.jellyfin_username or 'Connected', C['green'])
        elif kind == 'discord':
            if event.get('connected'):
                self._set_dc('Connected', C['green'])
            else:
                self._set_dc('Not connected', C['red'])
                if event.get('reason'):
                    self.set_status(str(event['reason']))
        elif kind == 'update_check':
            self._on_update_check(event)
        elif kind == 'update_progress':
            self.settings_page.update_bar.set_value(float(event.get('value') or 0) / 100)
        elif kind == 'update_downloaded':
            self._finish_update(event)

    # ---- updates
    def check_updates(self, silent: bool = False) -> None:
        if self._update_busy:
            return
        self._update_busy = True
        self._silent_update = silent
        self.settings_page.check_btn.setEnabled(False)
        self.settings_page.check_btn.setText('Checking…')

        def work() -> None:
            try:
                release = find_release(self.settings.update_repository)
                self.events.put({'type': 'update_check', 'release': release, 'newer': bool(release and is_newer(release))})
            except Exception as exc:  # network or API errors are expected offline
                self.events.put({'type': 'update_check', 'error': str(exc)})

        threading.Thread(target=work, daemon=True).start()

    def _on_update_check(self, event: dict[str, Any]) -> None:
        self._update_busy = False
        page = self.settings_page
        page.check_btn.setEnabled(True)
        page.check_btn.setText('Check now')
        silent = getattr(self, '_silent_update', False)
        release = event.get('release')
        if event.get('error'):
            if not silent:
                self.set_status(f'Update check failed: {str(event["error"])[:120]}')
            return
        if release and event.get('newer'):
            self._latest_release = release
            page.install_btn.setEnabled(True)
            page.version.setText(f'Version {__version__}  ·  {release.version} available')
            self.set_status(f'GhostyFlix {release.version} is ready to install.')
        else:
            self._latest_release = None
            page.install_btn.setEnabled(False)
            if not silent:
                self.set_status(f'You have the latest version · v{__version__}.')

    def install_update(self) -> None:
        if not self._latest_release or self._update_busy:
            return
        if not getattr(sys, 'frozen', False):
            open_release_page(self.settings.update_repository)
            self.set_status('Opened the release page. In-app install needs the packaged Windows app.')
            return
        self._update_busy = True
        page = self.settings_page
        page.install_btn.setEnabled(False)
        page.install_btn.setText('Downloading…')
        page.update_bar.set_value(0)
        page.update_bar.show()
        release = self._latest_release

        def work() -> None:
            try:
                package = download_release(release, lambda pct: self.events.put({'type': 'update_progress', 'value': pct}))
                self.events.put({'type': 'update_downloaded', 'path': str(package)})
            except Exception as exc:
                self.events.put({'type': 'update_downloaded', 'error': str(exc)})

        threading.Thread(target=work, daemon=True).start()

    def _finish_update(self, event: dict[str, Any]) -> None:
        self._update_busy = False
        page = self.settings_page
        if event.get('error'):
            page.install_btn.setEnabled(True)
            page.install_btn.setText('Install && restart')
            self.set_status(f'Update could not be installed: {str(event["error"])[:120]}')
            return
        try:
            self.set_status('Verified update downloaded. Restarting GhostyFlix…')
            self.service.close()
            launch_replacement(Path(str(event['path'])))
        except Exception as exc:
            page.install_btn.setEnabled(True)
            page.install_btn.setText('Install && restart')
            self.set_status(f'Could not start the installer: {str(exc)[:120]}')

    # ---- startup registration (Windows)
    def set_startup(self, enabled: bool) -> None:
        self.update_settings(open_on_startup=bool(enabled))
        if os.name != 'nt':
            return
        try:
            import winreg
            key_path = r'Software\Microsoft\Windows\CurrentVersion\Run'
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as registry:
                if enabled:
                    command = f'"{sys.executable}"' if getattr(sys, 'frozen', False) else f'"{sys.executable}" -m ghostyflix_rpc'
                    winreg.SetValueEx(registry, 'GhostyFlixRPC', 0, winreg.REG_SZ, command)
                else:
                    try:
                        winreg.DeleteValue(registry, 'GhostyFlixRPC')
                    except FileNotFoundError:
                        pass
        except OSError as exc:
            logging.warning('Could not update the Windows startup entry: %s', type(exc).__name__)
            QMessageBox.information(self, 'Startup setting not applied', 'Windows did not allow the startup entry to be changed.')

    # ---- tray and window lifecycle
    def _build_tray(self) -> None:
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        tray = QSystemTrayIcon(self._icon, self)
        tray.setToolTip(APP_NAME)
        menu = QMenu()
        show = QAction('Show GhostyFlix RPC', menu)
        show.triggered.connect(self.restore)
        quit_action = QAction('Exit', menu)
        quit_action.triggered.connect(self.quit_app)
        menu.addAction(show)
        menu.addSeparator()
        menu.addAction(quit_action)
        tray.setContextMenu(menu)
        tray.activated.connect(lambda reason: self.restore() if reason == QSystemTrayIcon.ActivationReason.Trigger else None)
        self._tray = tray
        self._tray_menu = menu

    def hide_to_tray(self) -> None:
        if self._tray is None:
            self.showMinimized()
            self.set_status('GhostyFlix is minimized. A system tray is not available here.')
            return
        self._tray.show()
        self.hide()

    def restore(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()
        if self._tray:
            self._tray.hide()

    def quit_app(self) -> None:
        self._quitting = True
        if self._tray:
            self._tray.hide()
        self._pump.stop()
        self.service.close()
        self.close()
        QApplication.quit()

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if not self._quitting and self.settings.close_to_tray and self._tray is not None:
            event.ignore()
            self.hide_to_tray()
            return
        if not self._quitting:
            self._quitting = True
            self._pump.stop()
            self.service.close()
        event.accept()

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        if os.name == 'nt':
            try:  # dark title bar on Windows 10/11
                import ctypes
                hwnd = int(self.winId())
                value = ctypes.c_int(1)
                ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(value), ctypes.sizeof(value))
            except Exception:
                pass
