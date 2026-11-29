"""Loopback-only Interciel Studio. No public deployment or inherited Jarvis actions."""
import argparse
import json
import mimetypes
import os
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs, unquote
from engine import Engine
from providers import Providers, Settings, StudioError, local_model_ready

ROOT = Path(__file__).parent
PUBLIC = ROOT / 'public'


class Server(ThreadingHTTPServer):
    daemon_threads = True
    def __init__(self, address, engine):
        self.engine = engine
        self.busy = threading.Lock()
        super().__init__(address, Handler)


class Handler(BaseHTTPRequestHandler):
    server_version = 'IntercielStudio'
    def log_message(self, *_args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(90)

    def headers_ok(self, write=False):
        host = self.headers.get('Host')
        expected = {f'127.0.0.1:{self.server.server_port}', f'localhost:{self.server.server_port}'}
        if host not in expected:
            raise StudioError('Hôte local invalide.', 403)
        if self.headers.get('Sec-Fetch-Site') not in {None, 'same-origin', 'none'}:
            raise StudioError('Requête extérieure refusée.', 403)
        if write and self.headers.get('Origin') != 'http://' + host:
            raise StudioError('Origine invalide.', 403)

    def send(self, status, body, mime='application/json; charset=utf-8', download=None, head=False):
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Permissions-Policy', 'camera=(), microphone=(self), geolocation=()')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; media-src 'self' blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        if download:
            self.send_header('Content-Disposition', f'attachment; filename="{download}"')
        self.end_headers()
        if not head:
            self.wfile.write(body)

    def json(self, data, status=200):
        self.send(status, json.dumps(data, ensure_ascii=False).encode())

    def error(self, error):
        self.json({'error': str(error)}, error.status)

    def do_HEAD(self):
        self.do_GET(head=True)

    def do_GET(self, head=False):
        try:
            self.headers_ok()
            path = unquote(urlsplit(self.path).path)
            if path == '/api/status':
                settings = self.server.engine.providers.settings
                payload = settings.public()
                payload['localAdaptive'] = local_model_ready(settings.local_model)
                return self.send(200, json.dumps(payload).encode(), head=head)
            if path == '/api/briefs':
                return self.send(200, json.dumps(self.server.engine.briefs, ensure_ascii=False).encode(), head=head)
            if path == '/api/brief':
                return self.send(200, json.dumps(self.server.engine.brief, ensure_ascii=False).encode(), head=head)
            if path == '/api/sessions':
                with self.server.engine.lock:
                    payload = self.server.engine.list_sessions()
                return self.send(200, json.dumps(payload).encode(), head=head)
            match = re.fullmatch(r'/api/sessions/([a-f0-9]{32})(?:/(export|media)/?([^/]*))?', path)
            if match:
                sid, action, name = match.groups()
                if action == 'export':
                    if not self.server.busy.acquire(blocking=False):
                        raise StudioError('Une opération est en cours. Réessayez ensuite.', 409)
                    try:
                        with self.server.engine.lock:
                            content = self.server.engine.export(sid, balanced=parse_qs(urlsplit(self.path).query).get('balanced') == ['1'])
                        return self.send(200, content, 'application/zip', 'interciel-interview.zip', head)
                    finally:
                        self.server.busy.release()
                if action == 'media':
                    with self.server.engine.lock:
                        file = self.server.engine.media(sid, name)
                    # A slow or cancelled audio download must not block session navigation.
                    return self.send(200, file.read_bytes(), mimetypes.guess_type(file.name)[0] or 'application/octet-stream', head=head)
                with self.server.engine.lock:
                    payload = json.dumps(self.server.engine.load(sid), ensure_ascii=False).encode()
                return self.send(200, payload, head=head)
            allowed = {'/': 'index.html', '/index.html': 'index.html', '/assets/app.js': 'assets/app.js',
                       '/assets/styles.css': 'assets/styles.css', '/assets/interciel-logo.png': 'assets/interciel-logo.png'}
            if path not in allowed:
                raise StudioError('Page introuvable.', 404)
            file = PUBLIC / allowed[path]
            self.send(200, file.read_bytes(), mimetypes.guess_type(file.name)[0] or 'application/octet-stream', head=head)
        except StudioError as error:
            self.error(error)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            self.error(StudioError('Impossible de lire cette ressource.', 500))

    def do_POST(self):
        acquired = False
        try:
            self.headers_ok(write=True)
            if self.headers.get('Transfer-Encoding'):
                raise StudioError('Encodage de transfert non accepté.', 400)
            try:
                size = int(self.headers.get('Content-Length', '0'))
            except ValueError:
                raise StudioError('Taille invalide.') from None
            if not 1 <= size <= 20_000_000:
                raise StudioError('Corps trop volumineux ou vide.', 413)
            acquired = self.server.busy.acquire(blocking=False)
            if not acquired:
                raise StudioError('Une opération est en cours. Votre prise locale est conservée.', 409)
            parsed = urlsplit(self.path)
            body = self.rfile.read(size)
            if len(body) != size:
                raise StudioError('Envoi incomplet.')
            audio_route = re.fullmatch(r'/api/sessions/([a-f0-9]{32})/audio', parsed.path)
            engine = self.server.engine
            with engine.lock:
                if audio_route:
                    query = parse_qs(parsed.query)
                    result = engine.add_audio(audio_route[1], query.get('turn', [''])[0], query.get('take', [''])[0], body,
                                              self.headers.get('Content-Type', ''), query.get('parent', [None])[0])
                else:
                    if size > 100_000 or self.headers.get('Content-Type', '').split(';')[0] != 'application/json':
                        raise StudioError('Requête JSON attendue.', 415)
                    try:
                        data = json.loads(body)
                        if not isinstance(data, dict):
                            raise ValueError()
                    except (ValueError, UnicodeError):
                        raise StudioError('JSON invalide.') from None
                    if parsed.path == '/api/sessions':
                        if 'mode' not in data or set(data) - {'mode', 'pilot', 'maxSeconds'}:
                            raise StudioError('Paramètres de création invalides.')
                        result = engine.create(data['mode'], data.get('pilot', 'book'), data.get('maxSeconds', 300))
                    else:
                        match = re.fullmatch(r'/api/sessions/([a-f0-9]{32})/(text|select|transcribe|review|notes|continuation|next|pause|end|speech)', parsed.path)
                        if not match:
                            raise StudioError('Action introuvable.', 404)
                        sid, action = match.groups()
                        allowed = {'text': {'turn', 'text', 'take'}, 'select': {'turn', 'take'}, 'transcribe': {'turn', 'source'}, 'review': {'turn', 'take', 'kind'}, 'notes': {'turn', 'take', 'text'}, 'continuation': {'turn', 'take', 'clip', 'included'},
                                   'next': {'turn', 'skip'}, 'pause': set(), 'end': set(), 'speech': {'turn'}}[action]
                        if set(data) - allowed:
                            raise StudioError('Paramètres inattendus.')
                        tid = data.get('turn')
                        if action == 'text':
                            result = engine.save_text(sid, tid, data.get('text'), data.get('take'))
                        elif action == 'select':
                            result = engine.select(sid, tid, data.get('take'))
                        elif action == 'transcribe':
                            result = engine.transcribe(sid, tid, data.get('source', 'openai'))
                        elif action == 'review':
                            result = engine.review(sid, tid, data.get('take'), data.get('kind', 'text'))
                        elif action == 'notes':
                            result = engine.notes(sid, tid, data.get('take'), data.get('text'))
                        elif action == 'continuation':
                            result = engine.continuation(sid, tid, data.get('take'), data.get('clip'), data.get('included'))
                        elif action == 'next':
                            if not isinstance(data.get('skip', False), bool):
                                raise StudioError('Paramètre skip invalide.')
                            result = engine.next(sid, tid, data.get('skip', False))
                        elif action == 'pause':
                            result = engine.pause(sid)
                        elif action == 'end':
                            result = engine.end(sid)
                        else:
                            result = engine.load(sid)
                            engine.speech(result, engine.turn(result, tid))
                self.json(result)
        except StudioError as error:
            self.error(error)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            self.error(StudioError('L’opération n’a pas abouti. Rechargez pour vérifier les éléments déjà sauvegardés.', 500))
        finally:
            if acquired:
                self.server.busy.release()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8092)
    args = parser.parse_args()
    os.umask(0o077)
    settings = Settings.load(ROOT / '.env')
    brief = json.loads((ROOT / 'brief.json').read_text())
    briefs = {'book': brief, 'politics': json.loads((ROOT / 'brief-politics.json').read_text())}
    engine = Engine(ROOT / 'data', brief, Providers(settings), briefs)
    with Server(('127.0.0.1', args.port), engine) as server:
        print(f'Interciel Studio: http://127.0.0.1:{server.server_port}', flush=True)
        print('Mode adaptatif configuré: ' + str(bool(settings.key)) + '. Aucun appel API au démarrage.', flush=True)
        server.serve_forever()


if __name__ == '__main__':
    main()
