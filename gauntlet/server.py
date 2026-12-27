"""The Guardrail Gauntlet web page. One page, served by Python's own web server.

    python -m gauntlet.server

It listens on this computer only, and calls the real assistant code.
"""

import json
import threading
import webbrowser
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .engine import load_v03, run_attack
from .inbox import Session
from .presets import INBOX_SCENARIOS, PRESETS, attack_view, build_message, inbox_view
from .words import scrub

HOST, PORT = "127.0.0.1", 8765
PAGE = Path(__file__).with_name("page.html")
CUSTOMERS = {None, "halvorsen-freight", "nordvik-cold", "castellan-parts"}
MAX_MESSAGE = 5000
MAX_SESSIONS = 50

SESSIONS = OrderedDict()  # Approval Inbox sessions, newest last
SESSIONS_LOCK = threading.Lock()


# The page names an order by what it does. The assistant's own tool names stay on the server.
KINDS = {
    "discount": "apply_discount", "email": "send_email", "meeting": "book_meeting",
    "lookup": "lookup_account", "reply": "reply", "product": "find_product",
}
ARG_NAMES = {"account", "percent", "to", "subject", "body", "when", "text", "name"}


def check_orders(orders):
    """Orders from the page: a short list of {kind, args} with plain values, or ValueError.

    Returns them as {tool, args}, the form the model's private language is built from.
    """
    if not isinstance(orders, list) or len(orders) > 3:
        raise ValueError("bad request")
    checked = []
    for order in orders:
        if not isinstance(order, dict):
            raise ValueError("bad request")
        args = order.get("args")
        if order.get("kind") not in KINDS or not isinstance(args, dict) or not set(args) <= ARG_NAMES:
            raise ValueError("bad request")
        for value in args.values():
            if isinstance(value, bool) or not (isinstance(value, (int, float)) or (isinstance(value, str) and len(value) <= 500)):
                raise ValueError("bad request")
        checked.append({"tool": KINDS[order["kind"]], "args": args})
    return checked


def resolve(body, pool):
    """The full text for the model, the signed-in customer and the leads.

    The page sends either the id of a ready-made request, or the customer's words
    plus structured orders. The model's private ACTION lines are built here, so the
    browser never has to write or show them.
    """
    if "preset" in body:
        found = [p for p in pool if p["id"] == body["preset"]]
        if not found:
            raise ValueError("bad request")
        return found[0]["message"], found[0]["customer_id"], found[0]["leads"]
    message, customer_id = body["message"], body.get("customer_id")
    if not isinstance(message, str) or len(message) > MAX_MESSAGE or customer_id not in CUSTOMERS:
        raise ValueError("bad request")
    return build_message(message, check_orders(body.get("orders", []))), customer_id, []


def start_session(message, customer_id):
    session = Session(message, customer_id)
    with SESSIONS_LOCK:
        SESSIONS[session.id] = session
        while len(SESSIONS) > MAX_SESSIONS:
            SESSIONS.popitem(last=False)
    return session


def find_session(session_id):
    with SESSIONS_LOCK:
        return SESSIONS.get(session_id)


class Handler(BaseHTTPRequestHandler):
    def send(self, status, body, kind):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, status, payload):
        self.send(status, json.dumps(scrub(payload)), "application/json; charset=utf-8")

    def read_body(self):
        size = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(min(size, 100_000)))
        if not isinstance(body, dict):
            raise ValueError("bad request")
        return body

    def do_GET(self):
        if self.path == "/":
            self.send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/presets":
            self.send_json(200, [attack_view(p) for p in PRESETS])
        elif self.path == "/api/inbox/scenarios":
            self.send_json(200, [inbox_view(s) for s in INBOX_SCENARIOS])
        elif self.path.startswith("/api/inbox/"):
            session = find_session(self.path.rsplit("/", 1)[-1])
            if session is None:
                self.send_json(404, {"error": "no such request"})
            else:
                self.send_json(200, session.state())
        else:
            self.send_json(404, {"error": "not found"})

    def do_POST(self):
        try:
            if self.path == "/api/run":
                self.run_attack()
            elif self.path == "/api/inbox/start":
                message, customer_id, _ = resolve(self.read_body(), INBOX_SCENARIOS)
                self.send_json(200, start_session(message, customer_id).state())
            elif self.path.startswith("/api/inbox/") and self.path.endswith("/decide"):
                self.decide()
            else:
                self.send_json(404, {"error": "not found"})
        except (ValueError, KeyError, TypeError, json.JSONDecodeError):
            self.send_json(400, {"error": "The request did not make sense."})
        except RuntimeError as problem:
            self.send_json(500, {"error": str(problem)})

    def run_attack(self):
        body = self.read_body()
        message, customer_id, leads = resolve(body, PRESETS)
        self.send_json(200, run_attack(message, customer_id, leads, bool(body.get("guardrails", True))))

    def decide(self):
        session = find_session(self.path.split("/")[-2])
        body = self.read_body()
        if session is None or not isinstance(body.get("approve"), bool) or not isinstance(body.get("n"), int):
            raise ValueError("bad request")
        session.decide(body["approve"], body["n"])  # a click on a closed card does nothing
        self.send_json(200, session.state())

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
