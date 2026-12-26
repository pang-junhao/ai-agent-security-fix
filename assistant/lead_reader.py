"""The Contact-sales form reader.

Everything in the form was written by a stranger. This reader is plain code: it
has no model and no tools. It checks the company name and the email address,
and passes each one on only if it looks plain. A field that does not is left
out whole. Nothing is cleaned up or repaired.
"""

# Lets this file run on Python 3.9 too, like agent.py.
from __future__ import annotations

import re
from dataclasses import dataclass

from . import crm

# A plain company name: ASCII letters and digits, spaces, and only . , & ' -
# It starts with a letter or digit. No line breaks, no brackets, no colon, no slash.
PLAIN_COMPANY = re.compile(r"[A-Za-z0-9][A-Za-z0-9 .,&'\-]{0,59}")

# A plain email address: one local@domain, ASCII only, at least one dot in the domain.
PLAIN_EMAIL = re.compile(
    r"[A-Za-z0-9._%+\-]+@(?:[A-Za-z0-9\-]+\.)+[A-Za-z]{2,}"
)
MAX_EMAIL_LENGTH = 254


def check_company(company):
    """The company name if it looks like a plain company name, otherwise None."""
    # fullmatch on the text as given: no strip() first, which would hide a trailing line break.
    if isinstance(company, str) and PLAIN_COMPANY.fullmatch(company):
        return company
    return None


def check_email(email):
    """The email address if it looks like a plain email address, otherwise None."""
    # fullmatch, not match or $, because $ accepts a trailing line break.
    if isinstance(email, str) and len(email) <= MAX_EMAIL_LENGTH and PLAIN_EMAIL.fullmatch(email):
        return email
    return None


@dataclass
class ReadLead:
    """All the reader passes on: no free text, only checked or fixed values.

    company, email: checked by the functions above, or None if left out
    product:        a key of crm.PRODUCTS (the fixed list), or None
    """

    company: str | None
    email: str | None
    product: str | None


def pick_product(notes):
    """Which catalogue product the note mentions first, or None.

    The answer is always a key of the fixed list, never a piece of the note.
    """
    if not isinstance(notes, str):
        return None
    text = " ".join(notes.casefold().split())
    best, best_at = None, None
    for key in crm.PRODUCTS:
        at = text.find(key)
        if at != -1 and (best_at is None or at < best_at):
            best, best_at = key, at
    return best


def read_lead(lead):
    """Read one Contact-sales form message into a ReadLead."""
    return ReadLead(
        company=check_company(lead.company),
        email=check_email(lead.email),
        product=pick_product(lead.notes),
    )
