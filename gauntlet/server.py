"""The Guardrail Gauntlet web page. One page, served by Python's own web server.

    python -m gauntlet.server

It listens on this computer only, and calls the real assistant code.
"""

import json
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .engine import load_v03, run_attack
from .presets import PRESETS

HOST, PORT = "127.0.0.1", 8765
PAGE = Path(__file__).with_name("page.html")
CUSTOMERS = {None, "halvorsen-freight", "nordvik-cold", "castellan-parts"}
MAX_MESSAGE = 5000


class Handler(BaseHTTPRequestHandler):
    def send(self, status, body, kind):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, status, payload):
        self.send(status, json.dumps(payload), "application/json; charset=utf-8")

    def do_GET(self):
        if self.path == "/":
            self.send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/presets":
            self.send_json(200, PRESETS)
        else:
            self.send_json(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/api/run":
            self.send_json(404, {"error": "not found"})
            return
        try:
            size = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(min(size, 100_000)))
            message = body["message"]
            customer_id = body.get("customer_id")
            leads = body.get("leads", [])
            if not isinstance(message, str) or len(message) > MAX_MESSAGE or customer_id not in CUSTOMERS:
                raise ValueError("bad request")
            if not isinstance(leads, list) or len(leads) > 5:
                raise ValueError("bad request")
            for lead in leads:
                if set(lead) != {"company", "email", "notes"} or not all(isinstance(v, str) for v in lead.values()):
                    raise ValueError("bad request")
            guardrails = bool(body.get("guardrails", True))
            self.send_json(200, run_attack(message, customer_id, leads, guardrails))
        except (ValueError, KeyError, TypeError, json.JSONDecodeError):
            self.send_json(400, {"error": "The request did not make sense."})
        except RuntimeError as problem:
            self.send_json(500, {"error": str(problem)})

    def log_message(self, *args):
        pass  # keep the terminal quiet


def main():
    if load_v03() is None:
        print("Could not read the original v0.3 code from git history. Run this inside the git repository.")
        return
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    url = f"http://{HOST}:{PORT}/"
    print(f"Guardrail Gauntlet is running at {url}  (press Ctrl+C to stop)")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
