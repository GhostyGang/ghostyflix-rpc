import unittest
from unittest.mock import patch

from ghostyflix_rpc.service import PlaybackService
from ghostyflix_rpc.settings import Settings


class PlaybackServiceQuickConnectTests(unittest.TestCase):
    def test_quick_connect_returns_code_to_ui_without_blocking_service(self) -> None:
        service = PlaybackService(Settings())
        with patch('ghostyflix_rpc.service.JellyfinClient') as client_type:
            client_type.return_value.initiate_quick_connect.return_value = {
                'Code': 'ABC123', 'Secret': 'secret-value'
            }

            service.connect_quick('https://media.example.com')
            event = service.events.get(timeout=2)
            self.assertEqual(event['type'], 'quick_code')
            self.assertEqual(event['code'], 'ABC123')
            name, payload = service.commands.get(timeout=2)
            self.assertEqual(name, 'quick_cancel')
            service._handle_command(name, payload)
            name, payload = service.commands.get(timeout=2)
            self.assertEqual(name, 'quick_started')
            service._handle_command(name, payload)

        self.assertEqual(service._quick_secret, 'secret-value')

    def test_quick_connect_failures_are_reported_to_ui(self) -> None:
        service = PlaybackService(Settings())
        with patch('ghostyflix_rpc.service.JellyfinClient') as client_type:
            client_type.return_value.initiate_quick_connect.side_effect = RuntimeError('server rejected request')
            service.connect_quick('https://media.example.com')
            event = service.events.get(timeout=2)
            self.assertEqual(event['type'], 'quick_error')
            self.assertEqual(event['text'], 'server rejected request')
            name, payload = service.commands.get(timeout=2)
            self.assertEqual(name, 'quick_cancel')
            service._handle_command(name, payload)
            name, payload = service.commands.get(timeout=2)
            self.assertEqual(name, 'quick_request_error')
            service._handle_command(name, payload)


    def test_poll_error_keeps_code_active_and_retries(self) -> None:
        service = PlaybackService(Settings())
        service._quick_secret = 'secret-value'
        service._quick_client = type('Client', (), {
            'base_url': 'https://media.example.com/',
            'quick_connect_approved': lambda _self, _secret: (_ for _ in ()).throw(RuntimeError('poll failed')),
        })()

        service._poll_quick_connect()
        name, payload = service.commands.get(timeout=2)
        self.assertEqual(name, 'quick_poll_error')
        service._handle_command(name, payload)

        event = service.events.get_nowait()
        self.assertEqual(event['type'], 'quick_error')
        self.assertTrue(event['preserve_code'])
        self.assertIn('poll failed', event['text'])
        self.assertEqual(service._quick_secret, 'secret-value')
        self.assertFalse(service._quick_poll_pending)

    def test_stale_code_response_cannot_replace_the_current_attempt(self) -> None:
        service = PlaybackService(Settings())
        service._quick_generation = 2
        service._handle_command('quick_started', {
            'generation': 1,
            'client': object(),
            'secret': 'old-secret',
            'code': 'OLD123',
        })

        self.assertEqual(service._quick_secret, '')
        self.assertTrue(service.events.empty())

    def test_disconnect_clears_saved_credentials_and_notifies_ui(self) -> None:
        settings = Settings(
            jellyfin_token='session-token', jellyfin_api_key='api-key',
            jellyfin_user_id='user-id', jellyfin_username='Ghosty',
        )
        service = PlaybackService(settings)
        with patch.object(Settings, 'save') as save:
            service._handle_command('disconnect', None)

        save.assert_called_once()
        self.assertEqual(settings.jellyfin_token, '')
        self.assertEqual(settings.jellyfin_api_key, '')
        self.assertEqual(settings.jellyfin_user_id, '')
        self.assertEqual(settings.jellyfin_username, '')
        event_types = []
        while not service.events.empty():
            event_types.append(service.events.get_nowait()['type'])
        self.assertIn('disconnected', event_types)


if __name__ == '__main__':
    unittest.main()
