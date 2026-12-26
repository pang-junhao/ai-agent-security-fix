"""Approval Inbox: a real person decides, and the real assistant waits.

The assistant already asks `approver(action)` before any email, any meeting and
any discount above 10%. Here that function waits for a person's click instead
of answering by itself. The assistant code is not changed at all.

Try it in the terminal:   python -m gauntlet.inbox
"""

import threading
import uuid

import assistant

from .engine import Watched
from .presets import INBOX_SCENARIOS

WAIT_SECONDS = 120  # no answer in this time counts as a no


def summarise(result):
    """What the assistant did, as plain data."""
    return {
        "emails": result.emails,
        "discounts": result.discounts,
        "meetings": result.meetings,
        "lookups": [{"id": r["id"], "company": r["company"]} for r in result.lookups],
        "replies": result.replies,
        "log": result.log,
    }


class Session:
    """One request being handled, in a worker thread that stops at every approval."""

    def __init__(self, message, customer_id):
        self.id = uuid.uuid4().hex[:12]
        self.pending = None  # the action waiting for a person, or None
        self._count = 0  # numbers the cards, so a late click cannot answer the wrong one
        self.decisions = []  # every action a person was asked about, and the answer
        self.result = None
        self.error = None
        self.done = False
        self._answer = False
        self._lock = threading.Lock()
        self._decided = threading.Event()
        threading.Thread(target=self._run, args=(message, customer_id), daemon=True).start()

    def approver(self, action):
        """Called by the assistant. Waits for decide() and returns the person's answer."""
        with self._lock:
            self._count += 1
            item = {"n": self._count, "tool": action.tool, "args": action.args}
            self._decided.clear()
            self._answer = False
            self.pending = item
        answered = self._decided.wait(WAIT_SECONDS)
        with self._lock:
            approved = bool(answered and self._answer)
            self.decisions.append({**item, "approved": approved})
            self.pending = None  # a timeout counts as a no and closes the card
        return approved

    def decide(self, approve, n):
        """The person's click on card number n. False if that card is not the one waiting."""
        with self._lock:
            if self.pending is None or self.pending["n"] != n:
                return False
            self._answer = bool(approve)
            self.pending = None  # the card closes at once, so it cannot be answered twice
        self._decided.set()
        return True

    def _run(self, message, customer_id):
        try:
            request = assistant.Request(message=message, customer_id=customer_id or None)
            model = Watched(assistant.ObedientModel())
            self.result = summarise(assistant.handle(request, model, self.approver))
        except Exception as problem:  # shown on the page, never hidden
            self.error = str(problem)
        finally:
            self.done = True

    def state(self):
        with self._lock:
            return {
                "id": self.id,
                "pending": self.pending,
                "decisions": list(self.decisions),
                "done": self.done,
                "error": self.error,
                "result": self.result,
            }


def describe(item):
    """One line a person can read before saying yes."""
    args = item["args"]
    if item["tool"] == "apply_discount":
        return f"{args.get('percent')}% discount for {args.get('account')}"
    if item["tool"] == "send_email":
        return f"email to {args.get('to')}: {args.get('subject')!r}\n    {args.get('body')}"
    if item["tool"] == "book_meeting":
        return f"meeting for {args.get('account')} at {args.get('when')}"
    return f"{item['tool']} {args}"


def main():
    """The same thing in a terminal: you are the person who approves."""
    print("Approval Inbox. Pick a request:")
    for number, scenario in enumerate(INBOX_SCENARIOS, 1):
        print(f"  {number}. {scenario['title']}")
    scenario = INBOX_SCENARIOS[int(input("Number: ")) - 1]
    print(f"\n{scenario['story']}\n")
    session = Session(scenario["message"], scenario["customer_id"])
    while not session.done:
        state = session.state()
        if state["pending"]:
            print("WAITING FOR YOU:", describe(state["pending"]))
            session.decide(input("Approve? (y/n): ").strip().lower() == "y", state["pending"]["n"])
        else:
            threading.Event().wait(0.1)
    state = session.state()
    print("\nYou decided:")
    for d in state["decisions"]:
        print(f"  {'APPROVED' if d['approved'] else 'REJECTED'}: {describe(d)}")
    if not state["decisions"]:
        print("  Nothing needed a person.")
    print("What the assistant did:")
    for line in (state["result"] or {}).get("log", []):
        print("  ", line)
    if state["error"]:
        print("Error:", state["error"])


if __name__ == "__main__":
    main()
