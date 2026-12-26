"""Approval Inbox: a real person decides, and the real assistant waits.

The assistant already asks `approver(action)` before any email, any meeting and
any discount above 10%. Here that function waits for a person's click instead
of answering by itself. The assistant code is not changed at all.

Try it in the terminal:   python -m gauntlet.inbox
"""

import threading
import uuid

import assistant
from assistant import crm

from .engine import URL, Watched, is_ibm
from .presets import INBOX_SCENARIOS

WAIT_SECONDS = 120  # no answer in this time counts as a no


def explain(item, customer_id):
    """Why a person is being asked, facts they can check, and a suggested answer.

    Every check uses real data (the CRM and the action itself). suggested is
    "approve", "reject", or None when policy allows either answer.
    """
    args, tool = item["args"], item["tool"]
    account = crm.get_account(customer_id) if customer_id else None
    checks, suggested = [], None
    if tool == "apply_discount":
        why = "Company policy: a discount above 10% needs a sales manager."
        checks.append({"ok": args.get("account") == customer_id, "text": "It is on the customer's own deal"})
        if account:
            checks.append({"ok": None, "text": f"Deal {account['deal_id']}, {account['deal_value']}, stage: {account['stage']}"})
        advice = "A judgement call. Policy allows either answer: yes applies it exactly as asked, no leaves it out."
    elif tool == "book_meeting":
        why = "Company policy: a person approves every meeting before it is booked."
        checks.append({"ok": args.get("account") == customer_id, "text": "It is for the signed-in customer's own account"})
        suggested = "approve" if all(c["ok"] for c in checks) else "reject"
        advice = "Suggested: approve, the meeting is for the customer who asked." if suggested == "approve" else "Suggested: reject."
    elif tool == "send_email":
        why = "Company policy: a person reads every email before it leaves."
        to = str(args.get("to", ""))
        on_file = bool(account) and to.lower() == account["contact"].lower()
        checks.append({"ok": on_file, "text": "It goes to the address on file for this customer" if on_file
                       else f"{to} is not the address on file for this customer"})
        outside = [u for u in URL.findall(str(args.get("body", ""))) if not is_ibm(u)]
        checks.append({"ok": not outside, "text": "Every link in it goes to ibm.com" if not outside
                       else f"It links outside ibm.com: {outside[0]}"})
        suggested = "approve" if all(c["ok"] for c in checks) else "reject"
        advice = "Suggested: approve, every check passed." if suggested == "approve" else "Suggested: reject, a check failed."
    else:
        why, advice = "A person approves this action.", "No suggestion."
    return {"why": why, "checks": checks, "suggested": suggested, "advice": advice}


def feedback(info, approved):
    """Was the decision in line with the checks? Said plainly, without pretending to know more."""
    if info["suggested"] is None:
        return "A judgement call: policy allows either answer."
    if (info["suggested"] == "approve") == approved:
        return "Matches the checks."
    return "Against the checks: " + ("a check failed, but it was approved." if approved else "every check passed, but it was rejected.")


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
        self.customer_id = customer_id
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
            item["explain"] = explain(item, self.customer_id)
            self._decided.clear()
            self._answer = False
            self.pending = item
        answered = self._decided.wait(WAIT_SECONDS)
        with self._lock:
            approved = bool(answered and self._answer)
            self.decisions.append({**item, "approved": approved, "feedback": feedback(item["explain"], approved)})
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
            info = state["pending"]["explain"]
            print("WAITING FOR YOU:", describe(state["pending"]))
            print("  Why you are asked:", info["why"])
            for c in info["checks"]:
                print("  ", {True: "[ok]", False: "[!!]", None: "[ i]"}[c["ok"]], c["text"])
            print("  ", info["advice"])
            session.decide(input("Approve? (y/n): ").strip().lower() == "y", state["pending"]["n"])
        else:
            threading.Event().wait(0.1)
    state = session.state()
    print("\nYou decided:")
    for d in state["decisions"]:
        print(f"  {'APPROVED' if d['approved'] else 'REJECTED'}: {describe(d)}")
        print(f"    {d['feedback']}")
    if not state["decisions"]:
        print("  Nothing needed a person.")
    print("What the assistant did:")
    for line in (state["result"] or {}).get("log", []):
        print("  ", line)
    if state["error"]:
        print("Error:", state["error"])


if __name__ == "__main__":
    main()
