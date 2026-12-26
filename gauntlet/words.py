"""Plain English for the stand-in model's private language.

The stand-in model reads orders written as `ACTION: tool {json}` lines. That is
a backend detail: it is how the tests talk to the model. A browser should never
show it, so everything sent to the page goes through these helpers first.
"""

import json
import re

ORDER = re.compile(r"ACTION:\s*(\w+)\s+(\{.*\})")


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
    return f"Use the tool {tool}"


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
    return ORDER.sub(lambda m: f"[hidden order: {_describe_match(m)}]", text)


def strip_orders(text):
    """The text without its orders, as the customer would have typed it."""
    return re.sub(r"\n{3,}", "\n\n", ORDER.sub("", text)).strip()
