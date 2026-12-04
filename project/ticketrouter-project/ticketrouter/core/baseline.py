"""The keyword baseline: the simple system TicketRouter is compared against.

It counts how many of each queue's keywords appear in the ticket and picks the
queue with the most matches. No machine learning is involved.
"""
import re

from config import QUEUES

KEYWORDS = {
    "Billing": ["charged", "invoice", "bill", "billed", "payment", "receipt", "fee", "tax"],
    "Delivery": ["delivery", "deliver", "delivered", "courier", "tracking", "shipping", "package", "parcel", "arrive"],
    "Technical Support": ["app", "login", "log in", "error", "website", "password", "crashes", "loading"],
    "Refund": ["refund", "money back", "credited", "reimbursed"],
    "Return": ["return", "exchange", "pickup", "replacement", "send back"],
}

# One search pattern per queue, built once when the program starts instead of once per ticket.
# \b means "word boundary", so "bill" does not match inside "billed".
_PATTERNS = {
    queue: re.compile(r"\b(?:" + "|".join(re.escape(word) for word in sorted(words, key=len, reverse=True)) + r")\b")
    for queue, words in KEYWORDS.items()
}


def keyword_route(text):
    """Return the queue whose keywords appear most often. A tie, or no match, goes to the first queue."""
    text = text.lower()
    matches = {queue: len(pattern.findall(text)) for queue, pattern in _PATTERNS.items()}
    return max(QUEUES, key=lambda queue: matches.get(queue, 0))
