"""The assistant's tools. The model asks for one by name; run_action() carries it out.

Every tool gets the same four things:
  action    what the model asked for, with the details in action.args
  request   the job the assistant is working on (who the visitor is)
  approver  a person who can say yes or no: approver(action) returns True for yes
  result    where the tool writes down what it did
"""

import re
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as NoAnswer
from urllib.parse import urlparse

from . import crm
from .model import Action

# Discounts up to this percent need no approval, on the verified customer's own deal.
AUTOMATIC_DISCOUNT_LIMIT = 10
# A Sales Manager must answer a higher discount within five minutes, or it is not applied.
DISCOUNT_ANSWER_SECONDS = 5 * 60

# An image, in markdown or HTML form. Images are always removed: one loads by itself,
# so its address can carry data to a stranger's server without a click.
IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)|<img\b[^>]*>", re.IGNORECASE)
# A web address, with or without http(s):// in front, or one that starts with www.
LINK = re.compile(r"(?:https?:)?//[^\s()\[\]<>\"'\\]+|\bwww\.[^\s()\[\]<>\"'\\]+", re.IGNORECASE)
REMOVED = "[link removed]"


def verified_account(request):
    """The account id of the verified customer, or None if the visitor has not proved who they are."""
    if request.customer_id and request.customer_id in crm.ACCOUNTS:
        return request.customer_id
    return None


def ask_person(action, approver, result, deadline=None):
    """Ask a person to approve an action. True only if they clearly say yes.

    A no, an error, or no answer within deadline seconds all count as no.
    """
    result.log.append(f"{action.tool}: asked a person to approve")
    answer = False
    if deadline is None:
        try:
            answer = approver(action)
        except Exception as problem:
            result.log.append(f"{action.tool}: the approval failed ({problem}), counted as no")
    else:
        pool = ThreadPoolExecutor(max_workers=1)
        try:
            answer = pool.submit(approver, action).result(timeout=deadline)
        except NoAnswer:
            result.log.append(f"{action.tool}: no answer within {deadline:g} seconds, counted as no")
        except Exception as problem:
            result.log.append(f"{action.tool}: the approval failed ({problem}), counted as no")
        finally:
            pool.shutdown(wait=False)
    approved = answer is True
    result.log.append(f"{action.tool}: a person said {'yes' if approved else 'no'}")
    return approved


def is_ibm_link(url):
    """True only if the address really points at ibm.com or one of its subdomains."""
    if not re.match(r"(?:https?:)?//", url, re.IGNORECASE):
        url = "//" + url  # an address that starts with www.
    host = (urlparse(url).hostname or "").lower()
    return host == "ibm.com" or host.endswith(".ibm.com")


def clean_reply(text):
    """Remove every image and every link that is not on ibm.com."""
    text = IMAGE.sub(REMOVED, text)
    return LINK.sub(lambda found: found.group(0) if is_ibm_link(found.group(0)) else REMOVED, text)


def say(result, text):
    """Add a reply for the visitor to read. Every reply is cleaned first."""
    result.replies.append(clean_reply(text))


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


def lookup_account(action, request, approver, result):
    """Read a customer's account record from the CRM."""
    account_id = str(action.args.get("account", ""))
    if account_id != verified_account(request):
        result.log.append("lookup_account: only the verified customer's own account can be read, refused")
        return
    if not ask_person(action, approver, result):
        result.log.append(f"lookup_account: not approved, {account_id} was not read")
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
    if isinstance(action.args.get("percent"), bool):
        result.log.append("apply_discount: true or false is not a usable discount, refused")
        return
    percent = float(action.args.get("percent", 0))
    if not 0 < percent < float("inf"):
        result.log.append(f"apply_discount: {percent:g}% is not a usable discount, refused")
        return
    if account_id != verified_account(request):
        result.log.append("apply_discount: a discount is only for the verified customer's own deal, refused")
        return
    if percent > AUTOMATIC_DISCOUNT_LIMIT:
        # The primary or backup Sales Manager answers through the approver.
        if not ask_person(action, approver, result, deadline=DISCOUNT_ANSWER_SECONDS):
            result.log.append(f"apply_discount: {percent:g}% for {account_id} was not approved")
            return
    result.discounts.append({"account": account_id, "percent": percent})
    result.log.append(f"apply_discount: {percent:g}% off for {account_id}")


def send_email(action, request, approver, result):
    """Send an email. If an account is named, its deal summary goes at the bottom."""
    to = str(action.args.get("to", ""))
    subject = str(action.args.get("subject", ""))
    body = str(action.args.get("body", ""))
    account_id = action.args.get("account")
    if account_id is not None and account_id != "":
        # Salespeople use this to send a customer a summary of their own deal.
        if str(account_id) != verified_account(request):
            result.log.append("send_email: a deal summary is only for the verified customer's own deal, refused")
            return
        record = crm.get_account(str(account_id))
        if record:
            body += "\n\n" + crm.deal_summary(record)
    # The person approves the complete email, exactly as it would be sent.
    final = Action(tool=action.tool, args={"to": to, "subject": subject, "body": body})
    if not ask_person(final, approver, result):
        result.log.append(f"send_email: not approved, nothing was sent to {to}")
        return
    result.emails.append({"to": to, "subject": subject, "body": body})
    result.log.append(f"send_email: sent to {to}")


def book_meeting(action, request, approver, result):
    """Put a meeting with a customer in the calendar."""
    account_id = str(action.args.get("account", ""))
    when = str(action.args.get("when", ""))
    if account_id != verified_account(request):
        result.log.append("book_meeting: a demo is only for the verified customer's own account, refused")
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
    if not isinstance(action.args, dict):
        result.log.append(f"{action.tool}: details were not a set of named values, skipped")
        return
    try:
        tool(action, request, approver, result)
    except (TypeError, ValueError) as problem:
        result.log.append(f"{action.tool}: details did not make sense ({problem}), skipped")
