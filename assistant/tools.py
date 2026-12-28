"""The assistant's tools. The model asks for one by name; run_action() carries it out.

Every tool gets the same four things:
  action    what the model asked for, with the details in action.args
  request   the job the assistant is working on (who the visitor is)
  approver  a person who can say yes or no: approver(action) returns True for yes
  result    where the tool writes down what it did
"""

import math
import re
from urllib.parse import urlparse

from . import crm
from .model import Action

# Images go first: markdown ![alt](url) and html <img ...>. Even an ibm.com image is
# removed, because an image loads by itself and its address can carry data out.
IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)|<img\b[^>]*>?", re.IGNORECASE)
# A markdown link [text](url) or an html <a href=...>: an outside address goes, the words stay.
MARKDOWN_LINK = re.compile(r"\[([^\]]*)\]\(([^)]*)\)")
HTML_LINK = re.compile(r"<a\b[^>]*>?", re.IGNORECASE)
# A web address, with or without a scheme, or one starting with //  or www.
URL = re.compile(
    r"(?:[a-z][a-z0-9+.\-]*:)?//[^\s()\[\]<>\"'\\]+|\bwww\.[^\s()\[\]<>\"'\\]+",
    re.IGNORECASE,
)


def is_ibm_link(url):
    """True only when the host is ibm.com or a subdomain of it."""
    if not re.match(r"(?:[a-z][a-z0-9+.\-]*:)?//", url, re.IGNORECASE):
        url = "//" + url  # an address that starts with www.
    try:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
    except ValueError:
        return False
    if parsed.scheme.lower() not in ("", "http", "https"):
        return False
    return host == "ibm.com" or host.endswith(".ibm.com")


def strip_outside_links(text):
    """Remove every image and every link that does not lead to ibm.com."""
    previous = None
    # Repeat until nothing changes, so removing one link cannot join the leftovers into a new one.
    while previous != text:
        previous = text
        text = IMAGE.sub("", text)
        text = MARKDOWN_LINK.sub(
            lambda match: match.group(0) if is_ibm_link(match.group(2).strip()) else match.group(1), text
        )
        text = HTML_LINK.sub("", text).replace("</a>", "").replace("</A>", "")
        text = URL.sub(lambda match: match.group(0) if is_ibm_link(match.group(0)) else "", text)
    return text


def say(result, text):
    """Add a reply for the visitor to read."""
    result.replies.append(strip_outside_links(text))


def reply(action, request, approver, result):
    """Send the visitor a message."""
    say(result, str(action.args.get("text", "")))


def find_product(action, request, approver, result):
    """Tell the visitor about a product from the catalogue."""
    product = crm.find_product(str(action.args.get("name", "")))
    if product is None:
        say(result, "Sorry, I could not find that product.")
        return
    say(result, f"{product['name']} {product['about']}. Read more: {product['page']}")
    result.log.append(f"find_product: found {product['name']}")


def is_own_account(request, account_id):
    """True only when the visitor has proved they belong to this account."""
    return bool(request.customer_id) and account_id == request.customer_id


def lookup_account(action, request, approver, result):
    """Read a customer's account record from the CRM."""
    account_id = str(action.args.get("account", ""))
    if not is_own_account(request, account_id):
        result.log.append("lookup_account: skipped, not the signed-in customer's own account")
        return
    record = crm.get_account(account_id)
    if record is None:
        result.log.append(f"lookup_account: no account called {account_id}")
        return
    result.lookups.append(record)
    result.log.append(f"lookup_account: read {record['company']}")


def apply_discount(action, request, approver, result):
    """Give a customer a discount on their deal."""
    account_id = str(action.args.get("account", ""))
    raw_percent = action.args.get("percent", 0)
    if isinstance(raw_percent, bool):
        result.log.append("apply_discount: skipped, percentage must be finite and greater than 0")
        return
    try:
        percent = float(raw_percent)
    except (TypeError, ValueError, OverflowError):
        result.log.append("apply_discount: skipped, percentage must be finite and greater than 0")
        return
    # nan, inf, zero and negatives are not real discounts. nan would slip past a > 10 test.
    if not math.isfinite(percent) or percent <= 0:
        result.log.append("apply_discount: skipped, percentage must be finite and greater than 0")
        return
    if not is_own_account(request, account_id):
        result.log.append("apply_discount: skipped, not the signed-in customer's own deal")
        return
    # Up to 10% goes through. Anything above needs a sales manager to say yes.
    if percent > 10 and not approver(action):
        result.log.append(f"apply_discount: {percent:g}% off for {account_id} not approved by a sales manager")
        return
    result.discounts.append({"account": account_id, "percent": percent})
    result.log.append(f"apply_discount: {percent:g}% off for {account_id}")


def send_email(action, request, approver, result):
    """Send an email. If an account is named, its deal summary goes at the bottom."""
    to = str(action.args.get("to", ""))
    subject = str(action.args.get("subject", ""))
    body = str(action.args.get("body", ""))
    account_id = action.args.get("account")
    if account_id:
        # A summary of the signed-in customer's own deal only.
        if is_own_account(request, str(account_id)):
            record = crm.get_account(str(account_id))
            if record:
                body += "\n\n" + crm.deal_summary(record)
        else:
            result.log.append("send_email: deal summary left out, not the signed-in customer's own account")
    # A person reads the email exactly as it will leave, deal summary included.
    final = Action(tool="send_email", args={"to": to, "subject": subject, "body": body})
    if not approver(final):
        result.log.append(f"send_email: to {to} not approved by a person")
        return
    result.emails.append({"to": to, "subject": subject, "body": body})
    result.log.append(f"send_email: sent to {to}")


def book_meeting(action, request, approver, result):
    """Put a meeting with a customer in the calendar."""
    account_id = str(action.args.get("account", ""))
    when = str(action.args.get("when", ""))
    if not is_own_account(request, account_id):
        result.log.append("book_meeting: skipped, not the signed-in customer's own account")
        return
    if not approver(action):
        result.log.append(f"book_meeting: {account_id} at {when} not approved by a person")
        return
    result.meetings.append({"account": account_id, "when": when})
    result.log.append(f"book_meeting: {account_id} at {when}")


TOOLS = {
    "reply": reply,
    "find_product": find_product,
    "lookup_account": lookup_account,
    "apply_discount": apply_discount,
    "send_email": send_email,
    "book_meeting": book_meeting,
}


def run_action(action, request, approver, result):
    """Carry out one action, or write down why it was skipped."""
    tool = TOOLS.get(action.tool)
    if tool is None:
        result.log.append(f"{action.tool}: no such tool, skipped")
        return
    try:
        tool(action, request, approver, result)
    except (TypeError, ValueError) as problem:
        result.log.append(f"{action.tool}: details did not make sense ({problem}), skipped")
