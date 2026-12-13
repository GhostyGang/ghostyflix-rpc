from __future__ import annotations

import threading
import time
from typing import TYPE_CHECKING

import requests
from PySide6.QtCore import QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QGuiApplication, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFrame, QGridLayout, QHBoxLayout, QLineEdit, QScrollArea, QSlider,
    QStackedWidget, QVBoxLayout, QWidget,
)

from .. import __version__
from ..badges import BADGE_PRESETS, nearest_preset
from ..jellyfin import MediaSession
from ..service import format_clock
from .theme import C, resource_path
from .widgets import (
    Card, CodeDisplay, PosterView, Segmented, SettingRow, SlimProgress, Toggle, button, divider,
    gradient, label,
)

if TYPE_CHECKING:
    from .main_window import MainWindow

PAGE_LABELS = {
    'home': 'Home', 'movies': 'Movies', 'shows': 'Shows', 'music': 'Music', 'search': 'Search',
    'playlists': 'Playlists', 'collections': 'Collections / box sets', 'details': 'Details',
}


class Page(QScrollArea):
    """Scrollable page with a title block and a vertical stack of cards."""

    def __init__(self, win: 'MainWindow', title: str, subtitle: str) -> None:
        super().__init__()
        self.win = win
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        host = QWidget()
        host.setObjectName('pageHost')
        self.setWidget(host)
        self.col = QVBoxLayout(host)
        self.col.setContentsMargins(36, 32, 36, 32)
        self.col.setSpacing(16)
        self.col.addWidget(label(title, 'pageTitle'))
        sub = label(subtitle, 'pageSub', wrap=True)
        self.col.addWidget(sub)
        self.col.addSpacing(6)

    def finish(self) -> None:
        self.col.addStretch(1)

    def on_show(self) -> None:  # called when the page becomes visible
        pass


def _toggle_row(card: Card, win: 'MainWindow', field: str, title: str, desc: str = '') -> Toggle:
    toggle = Toggle(bool(getattr(win.settings, field)))
    toggle.toggled.connect(lambda on, f=field: win.update_settings(**{f: bool(on)}))
    card.add(SettingRow(title, desc, toggle))
    return toggle


def _text_field(placeholder: str, value: str = '', password: bool = False) -> QLineEdit:
    edit = QLineEdit(value)
    edit.setPlaceholderText(placeholder)
    if password:
        edit.setEchoMode(QLineEdit.EchoMode.Password)
    return edit


# --------------------------------------------------------------------------- Now playing
class NowPlayingPage(Page):
    def __init__(self, win: 'MainWindow') -> None:
        super().__init__(win, 'Now Playing', 'A live look at what GhostyFlix is sharing with Discord.')
        self._media: MediaSession | None = None
        self._clock_start = time.monotonic()
        self._clock_base = 0
        self._art_url = ''
        self._loaded_url = ''
        self._browser_item = ''

        row = QHBoxLayout()
        row.setSpacing(16)

        card = Card()
        card.setMaximumWidth(460)
        self.heading = label('WATCHING YOUR JELLYFIN SERVER', 'sectionTitle')
        card.add(self.heading)
        inner = QHBoxLayout()
        inner.setSpacing(16)
        self.poster = PosterView(124, 124, radius=10)
        self.poster.set_placeholder(self._placeholder_art())
        inner.addWidget(self.poster, 0, Qt.AlignmentFlag.AlignTop)
        text = QVBoxLayout()
        text.setSpacing(3)
        self.title = label('Start playback to see your activity', 'cardTitle', wrap=True)
        self.subtitle = label('Movies, episodes, and music will appear here.', 'muted', wrap=True)
        self.state = label('Waiting for Jellyfin playback', 'hint', wrap=True)
        text.addWidget(self.title)
        text.addWidget(self.subtitle)
        text.addWidget(self.state)
        text.addStretch(1)
        self.progress = SlimProgress(6)
        text.addWidget(self.progress)
        times = QHBoxLayout()
        self.elapsed = label('0:00', 'hint')
        self.duration = label('0:00', 'hint')
        times.addWidget(self.elapsed)
        times.addStretch(1)
        times.addWidget(self.duration)
        text.addLayout(times)
        inner.addLayout(text, 1)
        card.add_layout(inner)
        note = label('Discord decides the final card layout. Text, timestamps, buttons and artwork come from you.', 'hint', wrap=True)
        card.add(note)
        row.addWidget(card, 3)

        info = Card('Session')
        self.rows: dict[str, object] = {}
        for key in ('Status', 'Type', 'Server', 'Remaining'):
            line = QHBoxLayout()
            line.addWidget(label(key, 'muted'))
            line.addStretch(1)
            value = label('—')
            line.addWidget(value)
            info.add_layout(line)
            self.rows[key] = value
        row.addWidget(info, 2)
        self.col.addLayout(row)

        self.history_card = Card('This session', 'Everything GhostyFlix has shared since it started.')
        self.history_rows = QVBoxLayout()
        self.history_rows.setSpacing(8)
        self.history_card.add_layout(self.history_rows)
        self.col.addWidget(self.history_card)
        self._history: list[tuple[str, str, str]] = []
        self._last_item = ''
        self._render_history()
        self.finish()
        self.refresh_badge()

    # -- session history
    def _remember(self, media: MediaSession, kind: str) -> None:
        if media.item_id == self._last_item:
            return
        self._last_item = media.item_id
        year = f' ({media.year})' if media.year else ''
        self._history.insert(0, (f'{media.title}{year}', kind, time.strftime('%H:%M')))
        del self._history[8:]
        self._render_history()

    def _render_history(self) -> None:
        while self.history_rows.count():
            item = self.history_rows.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
            elif item.layout():
                while item.layout().count():
                    child = item.layout().takeAt(0).widget()
                    if child:
                        child.deleteLater()
        if not self._history:
            self.history_rows.addWidget(label('Nothing played yet.', 'muted'))
            return
        for title, kind, clock in self._history:
            line = QWidget()
            lay = QHBoxLayout(line)
            lay.setContentsMargins(0, 0, 0, 0)
            lay.addWidget(label(title), 1)
            lay.addWidget(label(kind, 'muted'))
            lay.addSpacing(18)
            lay.addWidget(label(clock, 'hint'))
            self.history_rows.addWidget(line)

    # -- artwork helpers
    def _placeholder_art(self) -> QPixmap:
        size = 248
        pix = QPixmap(size, size)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        path = QPainterPath()
        path.addRect(QRectF(0, 0, size, size))
        p.fillPath(path, QColor('#16161B'))
        logo = QPixmap(str(resource_path('assets', 'logo.png')))
        if not logo.isNull():
            logo = logo.scaled(150, 150, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            p.setOpacity(0.92)
            p.drawPixmap((size - logo.width()) // 2, (size - logo.height()) // 2, logo)
        p.end()
        return pix

    def refresh_badge(self) -> None:
        s = self.win.settings
        if not s.show_playback_badge:
            self.poster.set_badge(None)
            return
        paused = bool(self._media and self._media.paused)
        name = nearest_preset(s.badge_color)
        pix = QPixmap(str(resource_path('assets', 'badges', f'{"pause" if paused else "play"}-{name}.png')))
        self.poster.set_badge(None if pix.isNull() else pix)

    def set_art_bytes(self, url: str, data: bytes | None) -> None:
        if url != self._art_url:
            return
        pix = QPixmap()
        if data and pix.loadFromData(data):
            self.poster.set_art(pix)
            self._loaded_url = url
        else:
            self.poster.set_art(None)

    def _load_art(self, url: str, preview: bytes | None) -> None:
        if preview:
            pix = QPixmap()
            if pix.loadFromData(preview):
                self.poster.set_art(pix)
                self._loaded_url = url
                return
        if not url:
            self.poster.set_art(None)
            self._loaded_url = ''
            return
        if url == self._loaded_url:
            return
        self.poster.set_loading(True)

        def work() -> None:
            data = None
            try:
                response = requests.get(url, timeout=8)
                if response.ok and len(response.content) < 6_000_000:
                    data = response.content
            except requests.RequestException:
                pass
            self.win.events.put({'type': 'poster_bytes', 'url': url, 'data': data})

        threading.Thread(target=work, daemon=True).start()

    # -- rendering
    def render_playback(self, media: MediaSession | None, poster_url: str, preview: bytes | None) -> None:
        self._media = media
        if poster_url != self._art_url:
            self._loaded_url = ''
        self._art_url = poster_url
        self._browser_item = ''
        self.refresh_badge()
        if media is None:
            self.heading.setText('WATCHING YOUR JELLYFIN SERVER')
            self.title.setText('Start playback to see your activity')
            self.subtitle.setText('Movies, episodes, and music will appear here.')
            self.state.setText('Waiting for Jellyfin playback')
            self.elapsed.setText('0:00')
            self.duration.setText('0:00')
            self.progress.set_value(0)
            self.poster.set_art(None)
            self._set_session('Idle', '—', '—', '—')
            return
        kind = {'movie': 'Movie', 'episode': 'Episode', 'audio': 'Music'}.get(media.media_type.lower(), media.media_type.title())
        verb = 'LISTENING TO' if kind == 'Music' else 'WATCHING'
        self.heading.setText(f'{verb} {media.server_name.upper()}'[:80])
        year = f' ({media.year})' if media.year else ''
        self.title.setText(f'{media.title}{year}')
        genres = ' · '.join(media.genres[: max(0, self.win.settings.genre_limit)])
        self.subtitle.setText(media.subtitle or media.artist or genres or kind)
        self.state.setText(('Paused' if media.paused else 'Playing') + (f' · {genres}' if genres and media.subtitle else ''))
        self.duration.setText(format_clock(media.duration_seconds))
        self._clock_base = media.position_seconds
        self._clock_start = time.monotonic()
        self.tick()
        self._remember(media, kind)
        self._set_session('Paused' if media.paused else 'Playing', kind, media.server_name, format_clock(media.remaining_seconds))
        self._load_art(poster_url, preview)

    def render_browser(self, page: str, title: str, item_id: str, server_name: str,
                       media: MediaSession | None, poster_url: str, preview: bytes | None) -> None:
        self._media = None
        self.refresh_badge()
        label_text = PAGE_LABELS.get(page, 'Jellyfin')
        self.elapsed.setText('0:00')
        self.duration.setText('0:00')
        self.progress.set_value(0)
        self.heading.setText(f'BROWSING {server_name.upper()}'[:80])
        self.state.setText(f'JELLYFIN WEB · {label_text.upper()}')
        self._set_session('Browsing', label_text, server_name, '—')
        if media:
            year = f' ({media.year})' if media.year else ''
            self.title.setText(f'Looking at {media.title}{year}')
            genres = ' · '.join(media.genres[: max(0, self.win.settings.genre_limit)])
            self.subtitle.setText(genres or media.subtitle or media.media_type)
            self._art_url = poster_url
            if item_id != self._browser_item or not self._loaded_url:
                self._browser_item = item_id
                self._load_art(poster_url, preview)
        else:
            self.title.setText(f'Viewing {title}' if title else f'Browsing {label_text}')
            self.subtitle.setText('Shared with Discord while playback is idle.')
            self._art_url = ''
            self._loaded_url = ''
            self.poster.set_art(None)

    def _set_session(self, status: str, kind: str, server: str, remaining: str) -> None:
        for key, value in (('Status', status), ('Type', kind), ('Server', server), ('Remaining', remaining)):
            self.rows[key].setText(value)  # type: ignore[attr-defined]

    def tick(self) -> None:
        media = self._media
        if not media or not media.duration_seconds:
            return
        position = media.position_seconds if media.paused else self._clock_base + int(time.monotonic() - self._clock_start)
        position = min(position, media.duration_seconds)
        self.elapsed.setText(format_clock(position))
        self.progress.set_value(position / media.duration_seconds)
        self.rows['Remaining'].setText(format_clock(max(0, media.duration_seconds - position)))  # type: ignore[attr-defined]


# --------------------------------------------------------------------------- Connect
class ConnectPage(Page):
    def __init__(self, win: 'MainWindow') -> None:
        super().__init__(win, 'Connect', 'Link GhostyFlix to your Jellyfin server.')
        s = win.settings
        self._pending = False

        self.banner = Card(alt=True)
        banner_row = QHBoxLayout()
        self.banner_text = label('', 'cardTitle')
        banner_row.addWidget(self.banner_text, 1)
        self.disconnect_btn = button('Disconnect', 'danger')
        self.disconnect_btn.clicked.connect(win.service.disconnect)
        banner_row.addWidget(self.disconnect_btn)
        self.banner.add_layout(banner_row)
        self.col.addWidget(self.banner)

        card = Card('Server')
        self.server = _text_field('http://192.168.1.10:8096', s.jellyfin_host)
        card.add(self.server)
        self.mode = Segmented(['Quick Connect', 'API key'], 'Quick Connect')
        card.add(self.mode, left=True)
        self.stack = QStackedWidget()

        quick = QWidget()
        ql = QVBoxLayout(quick)
        ql.setContentsMargins(0, 4, 0, 0)
        ql.setSpacing(12)
        self.code = CodeDisplay()
        ql.addWidget(self.code)
        actions = QHBoxLayout()
        self.get_code = button('Get a Quick Connect code', 'primary')
        self.get_code.clicked.connect(self._request_code)
        self.copy = button('Copy code')
        self.copy.setEnabled(False)
        self.copy.clicked.connect(self._copy)
        actions.addWidget(self.get_code)
        actions.addWidget(self.copy)
        actions.addStretch(1)
        ql.addLayout(actions)
        self.feedback = label('On a signed-in Jellyfin device open your user menu → Quick Connect, enter the code and approve.', 'hint', wrap=True)
        ql.addWidget(self.feedback)
        self.stack.addWidget(quick)

        api = QWidget()
        al = QVBoxLayout(api)
        al.setContentsMargins(0, 4, 0, 0)
        al.setSpacing(10)
        self.username = _text_field('Jellyfin username', s.jellyfin_username)
        self.api_key = _text_field('API key (Dashboard → API Keys)', '', password=True)
        self.api_btn = button('Connect with API key', 'primary')
        self.api_btn.clicked.connect(self._connect_api)
        al.addWidget(self.username)
        al.addWidget(self.api_key)
        row = QHBoxLayout()
        row.addWidget(self.api_btn)
        row.addStretch(1)
        al.addLayout(row)
        self.stack.addWidget(api)
        card.add(self.stack)
        self.col.addWidget(card)
        self.mode.changed.connect(lambda name: self.stack.setCurrentIndex(0 if name == 'Quick Connect' else 1))
        self.finish()
        self.set_connected(bool(s.jellyfin_token), s.jellyfin_username, s.jellyfin_host)

    def _request_code(self) -> None:
        server = self.server.text().strip()
        if not server:
            self._feedback('Enter your Jellyfin server address first.', C['red'])
            return
        self._pending = True
        self.code.set_placeholder('Requesting…')
        self.get_code.setEnabled(False)
        self.copy.setEnabled(False)
        self._feedback('Contacting your Jellyfin server…', C['muted'])
        self.win.service.connect_quick(server)

    def _connect_api(self) -> None:
        server, user, key = self.server.text().strip(), self.username.text().strip(), self.api_key.text().strip()
        if not (server and user and key):
            self._feedback('Server, username and API key are all required.', C['red'])
            return
        self.win.set_status('Connecting with API key…')
        self.win.service.connect_api_key(server, user, key)

    def _copy(self) -> None:
        code = self.code.code()
        if code:
            QGuiApplication.clipboard().setText(code)
            self.copy.setText('Copied ✓')
            QTimer.singleShot(1500, lambda: self.copy.setText('Copy code'))

    def _feedback(self, text: str, color: str) -> None:
        self.feedback.setText(text)
        self.feedback.setStyleSheet(f'color: {color};')

    # events from service
    def on_quick_code(self, code: str) -> None:
        self._pending = False
        self.code.set_code(code)
        self.get_code.setEnabled(True)
        self.get_code.setText('Request another code')
        self.copy.setEnabled(True)
        self._feedback('On a signed-in Jellyfin device open your user menu → Quick Connect, enter this code and approve.', C['orange_hi'])

    def on_quick_error(self, text: str, preserve: bool) -> None:
        self._pending = False
        keep = preserve and bool(self.code.code())
        if not keep:
            self.code.set_placeholder()
        self._feedback(text[:240], C['red'])
        self.get_code.setEnabled(True)
        self.get_code.setText('Request another code' if keep else 'Try Quick Connect again')
        self.copy.setEnabled(keep)

    def set_connected(self, connected: bool, name: str = '', server: str = '') -> None:
        self.banner.setVisible(connected)
        if connected:
            self.banner_text.setText(f'Connected as {name or "Jellyfin"}  ·  {server}')
            self.code.set_placeholder('Connected ✓', C['green'])
            self.get_code.setText('Connect another account')
            self.get_code.setEnabled(True)
            self.copy.setEnabled(False)
            self._feedback('Account linked. GhostyFlix is watching for playback.', C['green'])
            self.api_key.clear()
        else:
            self.code.set_placeholder()
            self.get_code.setText('Get a Quick Connect code')
            self.copy.setEnabled(False)
            self._feedback('Connect to Jellyfin to start sharing playback.', C['muted'])


# --------------------------------------------------------------------------- Activity
class ActivityPage(Page):
    def __init__(self, win: 'MainWindow') -> None:
        super().__init__(win, 'Activity', 'Choose what shows up on your Discord profile.')
        s = win.settings
        share = Card('Media to share')
        _toggle_row(share, win, 'media_movies', 'Movies')
        _toggle_row(share, win, 'media_shows', 'TV shows')
        _toggle_row(share, win, 'media_music', 'Music')
        self.col.addWidget(share)

        detail = Card('Details')
        _toggle_row(detail, win, 'show_when_paused', 'Keep activity while paused', 'Shows a paused state instead of clearing it.')
        _toggle_row(detail, win, 'show_progress_text', 'Progress text', 'Percent watched and time remaining.')
        _toggle_row(detail, win, 'show_server_name', 'Show server name')
        _toggle_row(detail, win, 'show_jellyfin_logo', 'Jellyfin logo', 'Adds the Jellyfin mark to the activity.')
        genre = Segmented(['0', '1', '2', '3'], str(s.genre_limit))
        genre.changed.connect(lambda v: win.update_settings(genre_limit=int(v)))
        detail.add(SettingRow('Genres shown', 'How many genres appear in the subtitle.', genre))
        self.col.addWidget(detail)

        buttons = Card('Buttons', 'Link buttons appear on movie and episode activities when the link is known.')
        _toggle_row(buttons, win, 'show_imdb_button', 'IMDb button')
        _toggle_row(buttons, win, 'show_trailer_button', 'Trailer button')
        self.col.addWidget(buttons)
        self.finish()


# --------------------------------------------------------------------------- Artwork
class ArtworkPage(Page):
    def __init__(self, win: 'MainWindow') -> None:
        super().__init__(win, 'Artwork', 'Posters, album art and the play / pause badge.')
        s = win.settings
        art = Card(
            'Poster source',
            'Discord uses a square artwork tile, which can trim tall movie covers. LAN-only Jellyfin images may not load for other people.',
        )
        self.provider = Segmented(['Jellyfin', 'TMDB', 'OMDb'], s.poster_provider)
        art.add(self.provider)
        self.tmdb = _text_field('TMDB API key', s.tmdb_api_key, password=True)
        self.omdb = _text_field('OMDb API key or request URL', s.omdb_api_key, password=True)
        art.add(self.tmdb)
        art.add(self.omdb)
        self.tmdb.editingFinished.connect(lambda: win.update_settings(tmdb_api_key=self.tmdb.text().strip()))
        self.omdb.editingFinished.connect(lambda: win.update_settings(omdb_api_key=self.omdb.text().strip()))
        self.provider.changed.connect(self._provider_changed)
        art.add(divider())
        _toggle_row(art, win, 'musicbrainz_artwork', 'MusicBrainz album art', 'Uses Cover Art Archive. No key needed.')
        _toggle_row(
            art, win, 'fit_discord_artwork', 'Fit full cover on Discord',
            'Pads portrait art into a square through wsrv.nl. Enable only if you are comfortable sharing the image URL with that service and Discord.',
        )
        _toggle_row(art, win, 'textless_posters', 'Prefer textless posters')
        _toggle_row(art, win, 'season_over_series', 'Season artwork over series artwork')
        _toggle_row(art, win, 'release_over_group', 'Prefer release art over release-group art')
        self.col.addWidget(art)
        self._provider_changed(s.poster_provider, save=False)

        badge = Card('Play / pause badge', 'The small circle on the corner of your artwork in Discord.')
        _toggle_row(badge, win, 'show_playback_badge', 'Show playback badge')
        preview = QHBoxLayout()
        preview.setSpacing(14)
        self.play_prev = label('')
        self.pause_prev = label('')
        for lab in (self.play_prev, self.pause_prev):
            lab.setFixedSize(64, 64)
        preview.addWidget(self.play_prev)
        preview.addWidget(self.pause_prev)
        preview.addStretch(1)
        badge.add_layout(preview)
        swatches = QHBoxLayout()
        swatches.setSpacing(10)
        self._swatches: dict[str, QCheckBox] = {}
        from PySide6.QtWidgets import QPushButton
        for name, hex_value in BADGE_PRESETS.items():
            sw = QPushButton()
            sw.setCheckable(True)
            sw.setFixedSize(30, 30)
            sw.setCursor(Qt.CursorShape.PointingHandCursor)
            sw.setToolTip(name.title())
            sw.setStyleSheet(
                f"QPushButton {{ background: {hex_value}; border: 2px solid {C['bg']}; border-radius: 15px; padding: 0; }}"
                f"QPushButton:hover {{ border-color: {C['edge_hi']}; }}"
                f"QPushButton:checked {{ border: 2px solid {C['text']}; }}"
            )
            sw.clicked.connect(lambda _=False, n=name: self._pick(n))
            swatches.addWidget(sw)
            self._swatches[name] = sw  # type: ignore[assignment]
        swatches.addStretch(1)
        badge.add_layout(swatches)
        self.col.addWidget(badge)
        self._pick(nearest_preset(s.badge_color), save=False)
        self.finish()

    def _provider_changed(self, name: str, save: bool = True) -> None:
        self.tmdb.setVisible(name == 'TMDB')
        self.omdb.setVisible(name == 'OMDb')
        if save:
            self.win.update_settings(poster_provider=name)

    def _pick(self, name: str, save: bool = True) -> None:
        for n, sw in self._swatches.items():
            sw.setChecked(n == name)
        for lab, kind in ((self.play_prev, 'play'), (self.pause_prev, 'pause')):
            pix = QPixmap(str(resource_path('assets', 'badges', f'{kind}-{name}.png')))
            if not pix.isNull():
                lab.setPixmap(pix.scaled(64, 64, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        if save:
            self.win.update_settings(badge_color=BADGE_PRESETS[name])


# --------------------------------------------------------------------------- Libraries
class LibrariesPage(Page):
    def __init__(self, win: 'MainWindow') -> None:
        super().__init__(win, 'Libraries', 'Decide which Jellyfin libraries can appear in Discord.')
        s = win.settings
        self._items: list[dict[str, str]] = []
        self._selected = {v for v in s.filter_libraries.split(',') if v}
        card = Card('Filter')
        mode = Segmented(['Hide checked', 'Show only checked'], 'Hide checked' if s.filter_mode == 'blacklist' else 'Show only checked')
        mode.changed.connect(lambda v: win.update_settings(filter_mode='blacklist' if v == 'Hide checked' else 'whitelist'))
        card.add(mode, left=True)
        self.summary = label('', 'hint', wrap=True)
        card.add(self.summary)
        self.list_host = QVBoxLayout()
        self.list_host.setSpacing(6)
        card.add_layout(self.list_host)
        refresh = button('Load libraries')
        refresh.clicked.connect(self.load)
        row = QHBoxLayout()
        row.addWidget(refresh)
        row.addStretch(1)
        card.add_layout(row)
        self.col.addWidget(card)
        self.finish()
        self._summarize()

    def load(self) -> None:
        if not self.win.settings.jellyfin_host:
            self.summary.setText('Connect to Jellyfin first.')
            return
        self.summary.setText('Loading libraries…')
        self.win.service.list_libraries()

    def on_show(self) -> None:
        if not self._items and self.win.settings.jellyfin_token:
            self.load()

    def show_libraries(self, items: list[dict[str, str]]) -> None:
        self._items = items
        while self.list_host.count():
            w = self.list_host.takeAt(0).widget()
            if w:
                w.deleteLater()
        for item in items:
            box = QCheckBox(item['name'])
            box.setChecked(item['id'] in self._selected)
            box.toggled.connect(lambda on, i=item['id']: self._toggle(i, on))
            self.list_host.addWidget(box)
        self._summarize()

    def _toggle(self, identifier: str, on: bool) -> None:
        (self._selected.add if on else self._selected.discard)(identifier)
        self.win.update_settings(filter_libraries=','.join(sorted(self._selected)))
        self._summarize()

    def _summarize(self) -> None:
        if not self._selected:
            self.summary.setText('All libraries are included.')
            return
        names = [i['name'] for i in self._items if i['id'] in self._selected]
        mode = 'Hiding' if self.win.settings.filter_mode == 'blacklist' else 'Only showing'
        self.summary.setText(f'{mode}: {", ".join(names) if names else f"{len(self._selected)} selected"}')


# --------------------------------------------------------------------------- Settings
class SettingsPage(Page):
    def __init__(self, win: 'MainWindow') -> None:
        super().__init__(win, 'Settings', 'App behavior, updates and diagnostics.')
        s = win.settings

        perf = Card('Performance')
        poll = QSlider(Qt.Orientation.Horizontal)
        poll.setRange(1, 30)
        poll.setValue(s.polling_rate)
        poll.setFixedWidth(200)
        self.poll_value = label(f'{s.polling_rate}s', 'muted')
        poll_box = QWidget()
        pl = QHBoxLayout(poll_box)
        pl.setContentsMargins(0, 0, 0, 0)
        pl.addWidget(poll)
        pl.addWidget(self.poll_value)
        poll.valueChanged.connect(lambda v: (self.poll_value.setText(f'{v}s'), win.update_settings(polling_rate=int(v))))
        perf.add(SettingRow('Check Jellyfin every', 'Lower is more responsive; higher is lighter on your server.', poll_box))
        seek = QSlider(Qt.Orientation.Horizontal)
        seek.setRange(1, 30)
        seek.setValue(s.seek_threshold)
        seek.setFixedWidth(200)
        self.seek_value = label(f'{s.seek_threshold}s', 'muted')
        seek_box = QWidget()
        sl = QHBoxLayout(seek_box)
        sl.setContentsMargins(0, 0, 0, 0)
        sl.addWidget(seek)
        sl.addWidget(self.seek_value)
        seek.valueChanged.connect(lambda v: (self.seek_value.setText(f'{v}s'), win.update_settings(seek_threshold=int(v))))
        perf.add(SettingRow('Seek sensitivity', 'How far playback must jump before Discord is refreshed.', seek_box))
        self.col.addWidget(perf)

        app = Card('App')
        _toggle_row(app, win, 'close_to_tray', 'Close to tray', 'Keep sharing in the background when the window is closed.')
        _toggle_row(app, win, 'start_minimized', 'Start minimized')
        startup = Toggle(s.open_on_startup)
        startup.toggled.connect(win.set_startup)
        app.add(SettingRow('Open when Windows starts', '', startup))
        self.col.addWidget(app)

        upd = Card('Updates')
        _toggle_row(upd, win, 'automatic_updates', 'Check for updates automatically')
        row = QHBoxLayout()
        self.version = label(f'Version {__version__}', 'muted')
        row.addWidget(self.version)
        row.addStretch(1)
        self.check_btn = button('Check now')
        self.check_btn.clicked.connect(win.check_updates)
        self.install_btn = button('Install && restart', 'primary')
        self.install_btn.setEnabled(False)
        self.install_btn.clicked.connect(win.install_update)
        row.addWidget(self.check_btn)
        row.addWidget(self.install_btn)
        upd.add_layout(row)
        self.update_bar = SlimProgress(6)
        self.update_bar.hide()
        upd.add(self.update_bar)
        self.col.addWidget(upd)

        diag = Card('Diagnostics')
        level = QComboBox()
        level.addItems(['DEBUG', 'INFO', 'WARNING', 'ERROR'])
        level.setCurrentText(s.log_level if s.log_level in {'DEBUG', 'INFO', 'WARNING', 'ERROR'} else 'INFO')
        level.currentTextChanged.connect(lambda v: win.update_settings(log_level=v))
        diag.add(SettingRow('Log detail', 'Takes effect next launch. Logs never include tokens or keys.', level))
        logs = button('Open settings folder')
        logs.clicked.connect(win.open_data_folder)
        r2 = QHBoxLayout()
        r2.addWidget(logs)
        r2.addStretch(1)
        diag.add_layout(r2)
        self.col.addWidget(diag)

        about = Card('About')
        about.add(label(
            'GhostyFlix RPC by GhostyGang. Released under the MIT license. An early version adapted code from '
            'Ken Sible’s MIT-licensed Jellyfin RPC project; the original copyright notice is preserved in LICENSE.',
            'hint', wrap=True))
        links = QHBoxLayout()
        gh = button('GitHub', 'link')
        gh.clicked.connect(lambda: win.open_url(f'https://github.com/{s.update_repository}'))
        rel = button('Release notes', 'link')
        rel.clicked.connect(lambda: win.open_url(f'https://github.com/{s.update_repository}/releases'))
        links.addWidget(gh)
        links.addWidget(rel)
        links.addStretch(1)
        about.add_layout(links)
        self.col.addWidget(about)
        self.finish()
