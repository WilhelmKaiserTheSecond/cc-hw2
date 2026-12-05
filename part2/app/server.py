"""HTTP API for the lab queue.

Bodies are plain text, not JSON:
  GET  /health                  200  ok
  POST /join   {"name": "..."}  200  ticket number, or 400 if the name is rejected
  POST /next                    200  name, or 404 empty

Listen on PORT (default 8000). The queue file is DATA_DIR/queue.txt
(DATA_DIR defaults to /data). main() must bind 0.0.0.0 so the published
port is reachable. serve() must use the host it is given.
"""

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from app.queue import join, take


def _make_handler(data_dir: str):
    queue_path = Path(data_dir) / "queue.txt"

    class Handler(BaseHTTPRequestHandler):
        def _send(self, status: int, body: str) -> None:
            data = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == "/health":
                self._send(200, "ok")
            else:
                self._send(404, "not found")

        def do_POST(self):
            if self.path == "/join":
                length = int(self.headers.get("Content-Length", 0))
                raw = self.rfile.read(length) if length else b""
                try:
                    payload = json.loads(raw.decode("utf-8"))
                    name = payload["name"]
                    ticket = join(queue_path, name)
                except (json.JSONDecodeError, KeyError, ValueError, TypeError, UnicodeDecodeError):
                    self._send(400, "invalid name")
                    return
                self._send(200, str(ticket))
            elif self.path == "/next":
                try:
                    name = take(queue_path)
                except LookupError:
                    self._send(404, "empty")
                    return
                self._send(200, name)
            else:
                self._send(404, "not found")

        def log_message(self, format, *args):
            pass

    return Handler


def serve(host: str, port: int, data_dir: str) -> None:
    """Listen until the process is stopped. Use join and take from app.queue."""
    Path(data_dir).mkdir(parents=True, exist_ok=True)
    handler = _make_handler(data_dir)
    server = ThreadingHTTPServer((host, port), handler)
    server.serve_forever()


def main() -> None:
    port = int(os.environ.get("PORT", "8000"))
    data_dir = os.environ.get("DATA_DIR", "/data")
    serve("0.0.0.0", port, data_dir)


if __name__ == "__main__":
    main()
