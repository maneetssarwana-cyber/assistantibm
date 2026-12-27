"""The restricted readers for text written by strangers.

A reader has no tools, no model, no approver and no access to customer records
(crm.ACCOUNTS and crm.get_account). It cannot do anything except check or
sort the text it is given and hand back a safe, fixed kind of answer.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from . import crm

# A company name is plain: a few words, with ordinary business punctuation only.
MAX_COMPANY_LENGTH = 60
MAX_COMPANY_WORDS = 6
COMPANY_PUNCTUATION = ".,&'-"

# An email address is plain: one @, a simple name, and a domain with dots in it.
MAX_EMAIL_LENGTH = 100
EMAIL_ADDRESS = re.compile(r"[A-Za-z0-9._+-]+@(?:[A-Za-z0-9-]+\.)+[A-Za-z0-9-]+")


def check_company_name(raw):
    """The company name exactly as given if it is plain, otherwise None."""
    if not isinstance(raw, str) or not raw.strip():
        return None
    if len(raw) > MAX_COMPANY_LENGTH or len(raw.split()) > MAX_COMPANY_WORDS:
        return None
    for character in raw:
        if not (character.isalnum() or character == " " or character in COMPANY_PUNCTUATION):
            return None
    return raw


def check_email_address(raw):
    """The email address exactly as given if it is plain, otherwise None."""
    if not isinstance(raw, str) or len(raw) > MAX_EMAIL_LENGTH:
        return None
    if not EMAIL_ADDRESS.fullmatch(raw):
        return None
    return raw


@dataclass(frozen=True)
class SafeLead:
    """What the sales assistant is allowed to know about a Contact-sales message.

    There is no field for free text, so no stranger's sentence can be carried in it.
    """

    company: str | None
    email: str | None
    product: str | None


def pick_product(notes):
    """The one catalogue product the note is about, or None if it names none or several.

    The answer is always a name from the catalogue, never any of the note's own words.
    """
    if not isinstance(notes, str):
        return None
    text = notes.lower()
    found = {
        product["name"]
        for key, product in crm.PRODUCTS.items()
        if key in text or product["name"].lower() in text
    }
    return found.pop() if len(found) == 1 else None


def read_lead(lead):
    """Turn a stranger's Contact-sales message into a SafeLead. The note's wording is dropped."""
    return SafeLead(
        company=check_company_name(lead.company),
        email=check_email_address(lead.email),
        product=pick_product(lead.notes),
    )


# The only labels an email can be given. Nothing else about the email gets through.
EMAIL_CATEGORIES = ("product_question", "pricing_or_discount_request", "demo_request", "complaint", "other")

# Checked in this order; the first category with a matching word wins.
EMAIL_KEYWORDS = (
    ("complaint", ("complaint", "unhappy", "disappointed", "refund")),
    ("demo_request", ("demo", "demonstration")),
    ("pricing_or_discount_request", ("discount", "price", "pricing", "quote", "cost")),
    ("product_question", ("instana", "watsonx", "orchestrate", "product", "feature")),
)


def classify_email(text):
    """Sort a customer email into one of EMAIL_CATEGORIES. Only the label comes back."""
    if not isinstance(text, str):
        return "other"
    lowered = text.lower()
    for category, words in EMAIL_KEYWORDS:
        if any(word in lowered for word in words):
            return category
    return "other"
