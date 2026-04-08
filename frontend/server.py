import json
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


ROOT = Path(__file__).resolve().parent
PORT = int(os.getenv("PORT", "8080"))


class FrontendHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _config_payload(self):
        return {
            "API_BASE": os.getenv("CRUXIA_API_BASE", "").strip(),
        }

    def _rewrite_path(self):
        path = self.path.split("?", 1)[0]

        if path == "/config.js":
            return True

        if path in {"/", ""}:
            self.path = "/index.html"
        elif path in {"/harvest-work", "/harvest-work/", "/how-it-works", "/how-it-works/"}:
            self.path = "/how-it-works.html"
        elif path in {"/pomodoro", "/pomodoro/"}:
            self.path = "/pomodoro.html"
        else:
            self.path = path

        return False

    def _serve_config(self):
        payload = self._config_payload()
        body = f"window.__CRUXIA_CONFIG__ = {json.dumps(payload)};"
        encoded = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/javascript; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def do_GET(self):
        if self._rewrite_path():
            self._serve_config()
            return

        return super().do_GET()

    def do_HEAD(self):
        if self._rewrite_path():
            payload = self._config_payload()
            body = f"window.__CRUXIA_CONFIG__ = {json.dumps(payload)};"
            encoded = body.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            return

        return super().do_HEAD()


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", PORT), FrontendHandler)
    print(f"Serving frontend on port {PORT}")
    server.serve_forever()
