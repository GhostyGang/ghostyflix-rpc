import os
import tempfile
import unittest

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ['APPDATA'] = tempfile.mkdtemp(prefix='ghostyflix-test-')

from ghostyflix_rpc.badges import BADGE_PRESETS, badge_url, nearest_preset  # noqa: E402
from ghostyflix_rpc.jellyfin import MediaSession  # noqa: E402
from ghostyflix_rpc.settings import Settings  # noqa: E402
from ghostyflix_rpc.ui.theme import resource_path  # noqa: E402

from test_window_close import make_window  # noqa: E402


def media(paused: bool = False, item: str = '1') -> MediaSession:
    return MediaSession(item, 'movie', 'Heat', '', 1995, ['Crime'], 600, 10200, paused, 'Home')


class BadgeTests(unittest.TestCase):
    def test_every_preset_has_a_rendered_play_and_pause_asset(self) -> None:
        for name in BADGE_PRESETS:
            for kind in ('play', 'pause'):
                self.assertTrue(resource_path('assets', 'badges', f'{kind}-{name}.png').exists(), f'{kind}-{name}')

    def test_nearest_preset_handles_bad_input(self) -> None:
        self.assertEqual(nearest_preset('#FF7628'), 'orange')
        self.assertEqual(nearest_preset('garbage'), 'orange')
        self.assertEqual(nearest_preset('#0000FF'), 'blue')

    def test_badge_urls_stay_within_discord_limit(self) -> None:
        for name, color in BADGE_PRESETS.items():
            self.assertLessEqual(len(badge_url(True, color)), 300, name)


class WindowBehaviorTests(unittest.TestCase):
    def test_updating_a_setting_saves_and_notifies_the_engine(self) -> None:
        window, service = make_window()
        window.update_settings(show_server_name=True)
        self.assertTrue(window.settings.show_server_name)
        self.assertIn('update_settings', service.calls)
        self.assertTrue(Settings.load().show_server_name)

    def test_playback_event_updates_preview_and_session_history(self) -> None:
        window, _ = make_window()
        window.events.put({'type': 'playback', 'media': media(), 'poster': '', 'preview_art': None})
        window._drain_events()
        self.assertIn('Heat (1995)', window.now.title.text())
        self.assertEqual(window.now.rows['Status'].text(), 'Playing')
        window.events.put({'type': 'playback', 'media': media(paused=True), 'poster': '', 'preview_art': None})
        window._drain_events()
        self.assertEqual(window.now.rows['Status'].text(), 'Paused')
        self.assertEqual(len(window.now._history), 1)

    def test_quick_connect_code_stays_visible_and_copyable(self) -> None:
        window, _ = make_window()
        window.events.put({'type': 'quick_code', 'code': '123456'})
        window._drain_events()
        page = window.connect_page
        self.assertEqual(page.code.code(), '123456')
        self.assertTrue(page.copy.isEnabled())
        window.events.put({'type': 'quick_error', 'text': 'try again', 'preserve_code': True})
        window._drain_events()
        self.assertEqual(page.code.code(), '123456')
        self.assertTrue(page.copy.isEnabled())

    def test_quick_connect_error_without_a_code_resets_the_display(self) -> None:
        window, _ = make_window()
        window.events.put({'type': 'quick_error', 'text': 'server unreachable'})
        window._drain_events()
        self.assertEqual(window.connect_page.code.code(), '')
        self.assertFalse(window.connect_page.copy.isEnabled())


if __name__ == '__main__':
    unittest.main()
