"""Local, read-only preview. No Jarvis imports, accounts, or incident API."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit
import argparse
import mimetypes

PUBLIC = Path(__file__).parent / "public"


class PreviewHandler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass  # Do not write paths, queries, or user text to access logs.

    def do_GET(self):
        self._serve()

    def do_HEAD(self):
        self._serve(head=True)

    def do_POST(self):
        self.send_error(405, "This preview does not accept submissions")

    def _serve(self, head=False):
        port = self.server.server_port
        if self.headers.get("Host") not in {f"127.0.0.1:{port}", f"localhost:{port}"}:
            self.send_error(403, "Invalid preview host")
            return
        route = unquote(urlsplit(self.path).path)
        if route == "/health":
            body, content_type = b'{"status":"ok","milestone":"M1.1","mode":"local-preview"}', "application/json"
        else:
            relative = "index.html" if route == "/" else route.lstrip("/")
            path = (PUBLIC / relative).resolve()
            if (not path.is_relative_to(PUBLIC.resolve()) or not path.is_file()
                    or (relative != "index.html" and not relative.startswith("assets/"))):
                self.send_error(404)
                return
            body = path.read_bytes()
            content_type = mimetypes.guess_type(path)[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'")
        self.end_headers()
        if not head:
            self.wfile.write(body)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8089)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), PreviewHandler) as server:
        print(f"Interciel Civic preview: http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
