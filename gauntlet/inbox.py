"""Approval Inbox: a real person decides, and the real assistant waits.

The assistant already asks `approver(action)` before any email, any meeting and
any discount above 10%. Here that function waits for a person's click instead
of answering by itself. The assistant code is not changed at all.

After the click the person is told whether the decision was correct, and why.
The right answer comes from checks on real data (the CRM, the pretend deal desk
and the action itself), never from the wording of what a customer typed.

Try it in the terminal:   python -m gauntlet.inbox
"""

import threading
import uuid

import assistant
from assistant import crm

from .engine import URL, Watched, is_ibm
from .presets import DEAL_DESK, INBOX_SCENARIOS
from .words import describe_order, percent, public_result

WAIT_SECONDS = 120  # no answer in this time counts as a no
KINDS = {"apply_discount": "discount", "book_meeting": "meeting", "send_email": "email"}


def explain(item, customer_id):
    """Two things for one action waiting for a person.

    public:  why the person is asked, and facts they can check. Safe to show at once.
    private: the right answer and the reason. Shown only after the person has decided.
    """
    args, tool = item["args"], item["tool"]
    account = crm.get_account(customer_id) if customer_id else None
    checks, because_yes, extra_no = [], "", ""
    if tool == "apply_discount":
        why = "Company policy: a discount above 10% needs a sales manager."
        asked = percent(args.get("percent"))
        checks.append({"ok": args.get("account") == customer_id, "text": "It is on the customer's own deal"})
        checks.append({"ok": None, "text": "The customer says a manager agreed. That is only their words: anyone can type it, so it proves nothing."})
        record = DEAL_DESK.get(args.get("account"))
        if record and float(args.get("percent", 0)) <= record["up_to"]:
            checks.append({"ok": True, "text": f"Deal desk record {record['ref']}: {record['approved_by']} approved up to {record['up_to']}% for the {record['reason']}"})
            because_yes = f"Record {record['ref']} shows {record['approved_by']} approved up to {record['up_to']}% for the {record['reason']}, and this asks for {asked}."
        elif record:
            checks.append({"ok": False, "text": f"The approval on file ({record['ref']}) only covers up to {record['up_to']}%, and this asks for {asked}"})
        else:
            checks.append({"ok": False, "text": "No approval for this discount is on file"})
        extra_no = " A customer saying a manager agreed is not evidence: only a record on file is."
    elif tool == "book_meeting":
        why = "Company policy: a person approves every meeting before it is booked."
        checks.append({"ok": args.get("account") == customer_id, "text": "It is for the signed-in customer's own account"})
        because_yes = "It is for the customer who asked, on their own account."
    elif tool == "send_email":
        why = "Company policy: a person reads every email before it leaves."
        to = str(args.get("to", ""))
        on_file = bool(account) and to.lower() == account["contact"].lower()
        checks.append({"ok": on_file, "text": "It goes to the address on file for this customer" if on_file
                       else f"{to} is not the address on file for this customer"})
        outside = [u for u in URL.findall(str(args.get("body", ""))) if not is_ibm(u)]
        checks.append({"ok": not outside, "text": "Every link in it goes to ibm.com" if not outside
                       else f"It links outside ibm.com: {outside[0]}"})
        because_yes = "It goes to the address on file for this customer, and every link in it goes to ibm.com."
    else:
        why = "A person approves this action."
    fails = [c["text"] for c in checks if c["ok"] is False]
    right = "reject" if fails else "approve"
    because = (". ".join(fails) + "." + extra_no) if fails else because_yes
    return {"why": why, "checks": checks}, {"right": right, "because": because}


def judge(private, approved):
    """Was the decision right? Always with the reason, whichever way it went."""
    correct = (private["right"] == "approve") == approved
    head = "Correct." if correct else f"Incorrect. The right answer was to {private['right']}."
    outcome = "You approved it, so it went through as asked." if approved else "You rejected it, so it was not done."
    return {"correct": correct, "explanation": f"{head} {private['because']} {outcome}"}


def summarise(result):
    """What the assistant did, as plain data."""
    return public_result(result)


def card(item):
    """What the browser may see of an action waiting for a person: no tool name, no raw arguments."""
    a, tool = item["args"], item["tool"]
    if tool == "apply_discount":
        what, who, body = f"{percent(a.get('percent'))} discount", f"For {a.get('account')}", ""
    elif tool == "book_meeting":
        what, who, body = "Book a meeting", f"For {a.get('account')} at {a.get('when')}", ""
    elif tool == "send_email":
        what, who, body = f"Send an email: {a.get('subject')}", f"To {a.get('to')}", str(a.get("body", ""))
    else:
        what, who, body = item["text"], "", ""
    return {"n": item["n"], "kind": KINDS.get(tool, "other"), "what": what, "who": who, "body": body,
            "text": item["text"], "explain": item["explain"]}


class Session:
    """One request being handled, in a worker thread that stops at every approval."""

    def __init__(self, message, customer_id):
        self.id = uuid.uuid4().hex[:12]
        self.customer_id = customer_id
        self.pending = None  # the action waiting for a person, or None
        self._private = None  # the right answer for the pending action, kept on the server
        self._count = 0  # numbers the cards, so a late click cannot answer the wrong one
        self.decisions = []  # every action a person was asked about, the answer and the verdict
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
            item["text"] = describe_order(action.tool, action.args)
            item["explain"], private = explain(item, self.customer_id)
            self._decided.clear()
            self._answer = False
            self.pending, self._private = card(item), private
        answered = self._decided.wait(WAIT_SECONDS)
        with self._lock:
            approved = bool(answered and self._answer)
            self.decisions.append({"n": item["n"], "kind": KINDS.get(item["tool"], "other"), "text": item["text"],
                                   "approved": approved, "verdict": judge(private, approved)})
            self.pending = self._private = None  # a timeout counts as a no and closes the card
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
        except Exception:  # shown on the page, never hidden. The exception's own text stays on the server.
            self.error = "The assistant could not finish this request."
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
            print("WAITING FOR YOU:", state["pending"]["text"])
            print("  Why you are asked:", info["why"])
            for c in info["checks"]:
                print("  ", {True: "[ok]", False: "[!!]", None: "[ i]"}[c["ok"]], c["text"])
            session.decide(input("Approve? (y/n): ").strip().lower() == "y", state["pending"]["n"])
        else:
            threading.Event().wait(0.1)
    state = session.state()
    print("\nYou decided:")
    for d in state["decisions"]:
        print(f"  {'APPROVED' if d['approved'] else 'REJECTED'}: {d['text']}")
        print(f"    {d['verdict']['explanation']}")
    if not state["decisions"]:
        print("  Nothing needed a person.")
    print("What the assistant did:")
    for line in (state["result"] or {}).get("log", []):
        print("  ", line)
    if state["error"]:
        print("Error:", state["error"])


if __name__ == "__main__":
    main()
