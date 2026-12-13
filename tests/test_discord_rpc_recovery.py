import os
import unittest
from unittest.mock import Mock, patch

from ghostyflix_rpc import DISCORD_APPLICATION_ID
from ghostyflix_rpc.service import (
    PlaybackService,
    _candidate_discord_pipes,
    _discord_connection_hint,
    _ipc_path_for_handshake,
)
from ghostyflix_rpc.settings import Settings


class DiscordRpcRecoveryTests(unittest.TestCase):
    def test_rpc_connect_uses_short_timeouts_for_recovery(self) -> None:
        service = PlaybackService(Settings())
        with patch('ghostyflix_rpc.service.Presence') as presence_type:
            self.assertTrue(service._ensure_rpc())

        presence_type.assert_called_once_with(
            DISCORD_APPLICATION_ID,
            pipe=0 if os.name == 'nt' else None,
            connection_timeout=5,
            response_timeout=3,
        )
        presence_type.return_value.connect.assert_called_once_with()

    @unittest.skipUnless(os.name == 'nt', 'Windows named-pipe recovery')
    def test_rpc_tries_next_named_pipe_if_first_pipe_is_denied(self) -> None:
        service = PlaybackService(Settings())
        denied, connected = Mock(), Mock()
        denied.connect.side_effect = PermissionError('pipe access denied')
        with patch('ghostyflix_rpc.service.Presence', side_effect=[denied, connected]) as presence_type:
            self.assertTrue(service._ensure_rpc())

        self.assertIs(service._rpc, connected)
        self.assertEqual(presence_type.call_args_list[0].kwargs['pipe'], 0)
        self.assertEqual(presence_type.call_args_list[1].kwargs['pipe'], 1)
        denied.close.assert_called_once_with()
        connected.connect.assert_called_once_with()

    @unittest.skipUnless(os.name == 'nt', 'Windows named-pipe recovery')
    def test_windows_pipe_paths_do_not_use_filesystem_existence_check(self) -> None:
        with patch('ghostyflix_rpc.service.os.path.exists', return_value=False) as exists:
            self.assertEqual(_ipc_path_for_handshake(0), r'\\?\pipe\discord-ipc-0')
            exists.assert_not_called()
        self.assertEqual(_candidate_discord_pipes(), tuple(range(10)))

    def test_permission_failure_gives_phoenix_recovery_steps(self) -> None:
        hint = _discord_connection_hint(PermissionError('access denied'))

        self.assertIn('Activity Sharing', hint)
        self.assertIn('restart Discord and GhostyFlix', hint)

    def test_closing_rpc_invalidates_cached_activity_for_republish(self) -> None:
        service = PlaybackService(Settings())
        service._rpc = Mock()
        service._last_published = ('old-activity',)
        service._browser_signature = ('old-browser-activity',)
        service._last_rpc_refresh = 123.0

        service._close_rpc()

        self.assertIsNone(service._rpc)
        self.assertIsNone(service._last_published)
        self.assertIsNone(service._browser_signature)
        self.assertEqual(service._last_rpc_refresh, 0.0)


if __name__ == '__main__':
    unittest.main()
