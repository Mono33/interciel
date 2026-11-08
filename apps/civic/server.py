"""Loopback Civic application and bounded text API. No Jarvis imports or incident API."""
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import BoundedSemaphore, Lock
from urllib.parse import unquote, urlsplit
import argparse
import json
import mimetypes
import time

from content_registry import ContentRegistry
from conversation import ConversationService
from providers import ChatError, make_provider
from settings import load_settings

PUBLIC = Path(__file__).parent / 'public'
MAX_BODY = 80000  # Bounded UTF-8 JSON envelope; semantic limits are tighter.


class CivicServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, service):
        super().__init__(address, PreviewHandler)
        self.service = service
        self.chat_slots = BoundedSemaphore(2)
        self.rate_lock, self.chat_times = Lock(), deque()

    def allow_chat(self):
        with self.rate_lock:
            now = time.monotonic()
            while self.chat_times and self.chat_times[0] <= now - 60:
                self.chat_times.popleft()
            if len(self.chat_times) >= 10:
                return False
            self.chat_times.append(now)
            return True

    def handle_error(self, request, client_address):
        # Do not log exception traces containing request/provider data.
        pass


class PreviewHandler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def log_message(self, *_args):
        pass

    def valid_host(self):
        port = self.server.server_port
        return self.headers.get('Host') in {f'127.0.0.1:{port}', f'localhost:{port}'}

    def respond(self, status, body, content_type='application/json', head=False):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type', content_type + ('; charset=utf-8' if content_type.startswith('text/') or content_type in {'application/json', 'application/javascript'} else ''))
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Permissions-Policy', 'camera=(), microphone=(), geolocation=()')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'")
        self.end_headers()
        if not head:
            self.wfile.write(body)

    def fail(self, code, message, status, head=False):
        self.respond(status, {'error': {'code': code, 'message': message}}, head=head)

    def do_GET(self):
        self._serve()

    def do_HEAD(self):
        self._serve(head=True)

    def do_POST(self):
        if not self.valid_host():
            return self.fail('invalid_host', 'Invalid local host.', 403)
        if urlsplit(self.path).path != '/api/chat':
            return self.fail('unsupported_action', 'This application does not accept incident submissions.', 405)
        if (self.headers.get('Origin') != 'http://' + self.headers.get('Host', '')
                or self.headers.get('Sec-Fetch-Site', 'same-origin') != 'same-origin'):
            return self.fail('invalid_origin', 'Conversation requests must come from this local application.', 403)
        if self.headers.get_content_type() != 'application/json':
            return self.fail('invalid_content_type', 'Use application/json.', 415)
        length = self.headers.get('Content-Length', '')
        if self.headers.get('Transfer-Encoding') or not length.isdigit() or not 0 < int(length) <= MAX_BODY:
            return self.fail('invalid_length', 'Invalid request size.', 413)
        try:
            raw = self.rfile.read(int(length))
            if len(raw) != int(length):
                return self.fail('invalid_request', 'Incomplete request.', 400)
            payload = json.loads(raw)
        except (ValueError, UnicodeError, TimeoutError):
            return self.fail('invalid_json', 'The conversation request could not be read.', 400)
        if not self.server.allow_chat():
            return self.fail('local_rate_limit', 'Please wait a minute before sending more questions.', 429)
        if not self.server.chat_slots.acquire(blocking=False):
            return self.fail('busy', 'Two AI requests are already running. Please wait.', 429)
        try:
            result = self.server.service.answer(payload)
            self.respond(200, result)
        except ChatError as error:
            self.fail(error.code, error.message, error.status)
        except Exception:
            self.fail('internal_error', 'The reply could not be completed. No answer is being shown.', 500)
        finally:
            self.server.chat_slots.release()

    def _serve(self, head=False):
        if not self.valid_host():
            return self.fail('invalid_host', 'Invalid local host.', 403, head)
        route = unquote(urlsplit(self.path).path)
        if route == '/health':
            return self.respond(200, {'status': 'ok', 'milestone': 'M2', 'mode': 'local-preview'}, head=head)
        if route == '/api/status':
            return self.respond(200, self.server.service.status(), head=head)
        if route == '/api/content':
            return self.respond(200, self.server.service.registry.public(), head=head)
        relative = 'index.html' if route == '/' else route.lstrip('/')
        path = (PUBLIC / relative).resolve()
        if (not path.is_relative_to(PUBLIC.resolve()) or not path.is_file()
                or (relative != 'index.html' and not relative.startswith('assets/'))):
            return self.fail('not_found', 'Not found.', 404, head)
        self.respond(200, path.read_bytes(), mimetypes.guess_type(path)[0] or 'application/octet-stream', head)


def make_service():
    settings = load_settings()
    return ConversationService(ContentRegistry(), settings, make_provider(settings))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8089)
    args = parser.parse_args()
    try:
        service = make_service()
    except (ValueError, KeyError, OSError):
        parser.exit(1, 'Invalid Civic configuration or content registry. Check the local setup and run content_registry.py.\n')
    with CivicServer(('127.0.0.1', args.port), service) as server:
        print(f'Interciel Civic preview: http://127.0.0.1:{server.server_port}', flush=True)
        print(f'AI: {"configured (access not yet verified)" if service.settings.configured else "not configured"}; content {service.registry.data["version"]}', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()
