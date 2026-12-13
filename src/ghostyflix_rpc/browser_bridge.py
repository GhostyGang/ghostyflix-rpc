from __future__ import annotations

import json
import logging
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import time
from typing import Any, Callable
from urllib.parse import urlsplit


class BrowserActivityBridge:
    """Small loopback-only endpoint for the optional browser companion."""

    def __init__(self, receive: Callable[[dict[str, Any]], None], port: int = 47861) -> None:
        self._receive = receive
        self._server: ThreadingHTTPServer | None = None
        self._thread: Thread | None = None
        self._port = port

    def start(self) -> None:
        bridge = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, _format: str, *_args: Any) -> None:
                return

            def _reply(self, status: int, origin: str = '', body: dict[str, Any] | None = None) -> None:
                encoded = json.dumps(body).encode('utf-8') if body is not None else b''
                self.send_response(status)
                if origin.startswith(('chrome-extension://', 'moz-extension://', 'safari-web-extension://')):
                    self.send_header('Access-Control-Allow-Origin', origin)
                    self.send_header('Vary', 'Origin')
                    self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
                    self.send_header('Access-Control-Allow-Headers', 'Content-Type')
                    # Chromium may treat an extension request to loopback as a
                    # private-network request and require this preflight header.
                    self.send_header('Access-Control-Allow-Private-Network', 'true')
                self.send_header('Content-Type', 'application/json; charset=utf-8')
                self.send_header('Cache-Control', 'no-store')
                self.send_header('Content-Length', str(len(encoded)))
                self.end_headers()
                if encoded:
                    self.wfile.write(encoded)

            def do_GET(self) -> None:
                origin = self.headers.get('Origin', '')
                host = self.headers.get('Host', '')
                if (
                    host not in {f'127.0.0.1:{bridge._port}', f'localhost:{bridge._port}'}
                    or self.path != '/v1/health'
                    or not origin.startswith(('chrome-extension://', 'moz-extension://', 'safari-web-extension://'))
                ):
                    self._reply(403)
                    return
                self._reply(200, origin, {'ok': True, 'protocol': 2})

            def do_OPTIONS(self) -> None:
                origin = self.headers.get('Origin', '')
                if self.path == '/v1/activity' and origin.startswith(('chrome-extension://', 'moz-extension://', 'safari-web-extension://')):
                    self._reply(204, origin)
                else:
                    self._reply(403)

            def do_POST(self) -> None:
                origin = self.headers.get('Origin', '')
                host = self.headers.get('Host', '')
                if host not in {f'127.0.0.1:{bridge._port}', f'localhost:{bridge._port}'}:
                    self._reply(403)
                    return
                if self.path != '/v1/activity' or not origin.startswith(('chrome-extension://', 'moz-extension://', 'safari-web-extension://')):
                    self._reply(403)
                    return
                try:
                    length = int(self.headers.get('Content-Length', '0'))
                    if length < 1 or length > 4096:
                        raise ValueError('Invalid request size')
                    body = json.loads(self.rfile.read(length))
                    if not isinstance(body, dict):
                        raise ValueError('Expected an object')
                    if body.get('protocol') not in (None, 1, 2):
                        self._reply(426, origin, {'ok': False, 'error': 'Unsupported protocol'})
                        return
                    if body.get('page') not in {
                        'idle', 'home', 'movies', 'shows', 'music', 'search',
                        'playlists', 'collections', 'details',
                    }:
                        raise ValueError('Unknown activity page')
                    if not isinstance(body.get('server'), str) or len(body['server']) > 512:
                        raise ValueError('Invalid server origin')
                    if not isinstance(body.get('title', ''), str) or len(body.get('title', '')) > 100:
                        raise ValueError('Invalid title')
                    # Companion 0.2.1 did not carry a protocol or timestamp.
                    # Keep that installed build working while the newer
                    # companion uses timestamps to discard out-of-order tab events.
                    body.setdefault('protocol', 1)
                    body.setdefault('observed_at', int(time.time() * 1000))
                    bridge._receive(body)
                except (ValueError, TypeError, json.JSONDecodeError):
                    self._reply(400, origin, {'ok': False, 'error': 'Invalid activity payload'})
                    return
                self._reply(202, origin, {'ok': True, 'accepted': True})

        try:
            self._server = ThreadingHTTPServer(('127.0.0.1', self._port), Handler)
            self._server.daemon_threads = True
        except OSError as exc:
            logging.warning('Browser activity bridge could not start: %s', exc)
            return
        self._thread = Thread(target=self._server.serve_forever, name='GhostyFlix browser bridge', daemon=True)
        self._thread.start()

    def close(self) -> None:
        if self._server:
            self._server.shutdown()
            self._server.server_close()
            self._server = None
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1)
        self._thread = None


def normalized_origin(value: str) -> str:
    parsed = urlsplit(value)
    if parsed.scheme not in {'http', 'https'} or not parsed.netloc:
        return ''
    return f'{parsed.scheme}://{parsed.netloc}'.lower()


def same_jellyfin_origin(left: str, right: str) -> bool:
    """Match a configured Jellyfin URL to standard web/API endpoint aliases.

    Jellyfin commonly exposes HTTP on 80/8096 and HTTPS on 443/8920. A reverse
    proxy can serve the browser over HTTPS while the desktop app connects to
    the HTTP endpoint, so allow only these standard ports on the same hostname.
    """
    first = urlsplit(left)
    second = urlsplit(right)
    if first.scheme not in {'http', 'https'} or second.scheme not in {'http', 'https'}:
        return False
    if not first.hostname or first.hostname.lower() != (second.hostname or '').lower():
        return False
    try:
        first_port = first.port or (80 if first.scheme == 'http' else 443)
        second_port = second.port or (80 if second.scheme == 'http' else 443)
    except ValueError:
        return False
    if first_port == second_port:
        return first.scheme == second.scheme
    http_ports = {80, 8096}
    https_ports = {443, 8920}
    if first.scheme == 'http' and second.scheme == 'https':
        return first_port in http_ports and second_port in https_ports
    if first.scheme == 'https' and second.scheme == 'http':
        return first_port in https_ports and second_port in http_ports
    same_scheme_ports = http_ports if first.scheme == 'http' else https_ports
    return first_port in same_scheme_ports and second_port in same_scheme_ports
