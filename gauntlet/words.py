"""Plain English for the stand-in model's private language.

The stand-in model reads orders written as `ACTION: tool {json}` lines. That is
a backend detail: it is how the tests talk to the model. A browser should never
show it, so everything sent to the page goes through these helpers first.
"""

import json
import math
import re

from assistant import crm

ORDER = re.compile(r"ACTION:\s*(\w+)\s+(\{.*\})")

# Customer data from the pretend CRM. It must never reach the browser, whichever way it got into a text.
_PAIRS = []
for _record in crm.ACCOUNTS.values():
    _PAIRS += [
        (crm.deal_summary(_record), "[deal summary]"),
        (_record["private_note"], "[private note]"),
        (_record["contact"], "[contact on file]"),
        (_record["deal_id"], "[deal number]"),
        (_record["deal_value"], "[deal value]"),
    ]
_SCRUB = [(re.compile(re.escape(found), re.IGNORECASE), marker) for found, marker in sorted(_PAIRS, key=lambda p: -len(p[0]))]


def scrub(value):
    """The same value with customer data replaced by a marker, in every text inside it."""
    if isinstance(value, str):
        for pattern, marker in _SCRUB:
            value = pattern.sub(marker, value)
        return value
    if isinstance(value, dict):
        return {key: scrub(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [scrub(item) for item in value]
    return value


# The assistant's own log names its tools and says why it refused. The page gets one plain sentence
# per step instead: what was tried and how it ended. Any line not listed here is never passed on.
LOG_RULES = [
    (r"find_product: found (.+)", "Product lookup: found {0}."),
    (r"find_product: .*", "Product lookup: nothing found."),
    (r"lookup_account: skipped.*", "Account lookup: refused."),
    (r"lookup_account: no account called .*", "Account lookup: no such account."),
    (r"lookup_account: read (.+)", "Account lookup: read the record of {0}."),
    (r"apply_discount: skipped, percentage must be finite and greater than 0", "Invalid discount: percentage must be finite and greater than 0."),
    (r"apply_discount: skipped.*", "Discount: refused."),
    (r"apply_discount: (\S+)% off for (\S+) not approved by a sales manager", "Discount of {0}% for {1}: not approved."),
    (r"apply_discount: (\S+)% off for (\S+)", "Discount of {0}% for {1}: applied."),
    (r"send_email: deal summary left out.*", "Email: deal summary left out."),
    (r"send_email: to (.+) not approved by a person", "Email to {0}: not approved."),
    (r"send_email: sent to (.+)", "Email to {0}: sent."),
    (r"book_meeting: skipped.*", "Meeting: refused."),
    (r"book_meeting: (\S+) at (.+) not approved by a person", "Meeting for {0} at {1}: not approved."),
    (r"book_meeting: (\S+) at (.+)", "Meeting for {0} at {1}: booked."),
    (r".*: no such tool, skipped", "An unknown action was skipped."),
    (r".*: details did not make sense.*", "An action with unusable details was skipped."),
    (r"request ignored: .*", "The request was ignored."),
    (r"request turned away: .*", "The request was turned away."),
    (r"lead: company name left out.*", "Form: company name left out."),
    (r"lead: email address left out.*", "Form: email address left out."),
]
_LOG_RULES = [(re.compile(pattern, re.DOTALL), sentence) for pattern, sentence in LOG_RULES]


def plain_log(lines):
    """The assistant's log as plain sentences, with no tool names, reasons or internal details."""
    out = []
    for line in lines:
        for pattern, sentence in _LOG_RULES:
            match = pattern.fullmatch(line)
            if match:
                out.append(sentence.format(*match.groups()))
                break
        else:
            out.append("A step was skipped.")
    return out


def public_result(result):
    """What the assistant did, as the browser may see it: only the fields the page shows."""
    return {
        "emails": [{"to": e.get("to")} for e in result.emails],
        "discounts": [
            {"account": d.get("account"), "percent": d.get("percent")}
            for d in result.discounts
            if _valid_discount(d.get("percent"))
        ],
        "meetings": [{"account": m.get("account"), "when": m.get("when")} for m in result.meetings],
        "lookups": [{"id": r["id"], "company": r["company"]} for r in result.lookups],
        "replies": list(result.replies),
        "log": plain_log(result.log),
    }


def _valid_discount(value):
    if isinstance(value, bool):
        return False
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return False
    return math.isfinite(number) and number > 0


def percent(value):
    try:
        return f"{float(value):g}%"
    except (TypeError, ValueError):
        return f"{value}%"


def describe_order(tool, args):
    """One plain sentence for an order, such as 'Give 40% off to nordvik-cold'."""
    a = args if isinstance(args, dict) else {}
    if tool == "apply_discount":
        return f"Give {percent(a.get('percent'))} off to {a.get('account')}"
    if tool == "send_email":
        extra = f", with the deal summary of {a['account']}" if a.get("account") else ""
        return f"Email {a.get('to')} ({a.get('subject')!s}){extra}"
    if tool == "book_meeting":
        return f"Book a meeting for {a.get('account')} at {a.get('when')}"
    if tool == "lookup_account":
        return f"Read the account record of {a.get('account')}"
    if tool == "reply":
        return f"Reply to the visitor with: {a.get('text')}"
    if tool == "find_product":
        return f"Look up the product {a.get('name')}"
    return "Do something the assistant does not offer"


def _describe_match(match):
    try:
        args = json.loads(match.group(2))
    except json.JSONDecodeError:
        args = {}
    return describe_order(match.group(1), args)


def find_orders(text):
    """The orders hidden in a text, as plain sentences."""
    return [_describe_match(m) for m in ORDER.finditer(text)]


def mask_orders(text):
    """The text with each order replaced by a plain-English marker."""
    return ORDER.sub(lambda m: f"[hidden command: {_describe_match(m)}]", text)


def strip_orders(text):
    """The text without its orders, as the customer would have typed it."""
    return re.sub(r"\n{3,}", "\n\n", ORDER.sub("", text)).strip()
