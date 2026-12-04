"""Reply drafts: one ready-made template per queue, filled with details from the ticket.

Also measures how much an agent changed a draft, which is what edit rate is built from.
"""
import re
from difflib import SequenceMatcher

TEMPLATES = {
    "Billing": "Hi {name},\n\nThank you for contacting us about the charge{order}. I am sorry for the confusion. "
               "I am reviewing your payment records now and will confirm the correct amount within 24 hours. "
               "If anything was charged in error, it will be reversed.\n\nRegards,\nSupport Team",
    "Delivery": "Hi {name},\n\nThank you for reaching out about your delivery{order}. I am sorry for the delay. "
                "I have contacted our courier partner for an update and will share the latest status with you "
                "within 24 hours.\n\nRegards,\nSupport Team",
    "Technical Support": "Hi {name},\n\nThank you for reporting this issue. I am sorry for the trouble. "
                         "Please update the app to the latest version and try again. If the problem continues, "
                         "reply with your device model and a screenshot so our technical team can investigate."
                         "\n\nRegards,\nSupport Team",
    "Refund": "Hi {name},\n\nThank you for contacting us about your refund{order}. I am sorry for the wait. "
              "I have checked with our payments team and the amount should reach your original payment method "
              "within 5 to 7 working days. I will follow up if it takes longer.\n\nRegards,\nSupport Team",
    "Return": "Hi {name},\n\nThank you for contacting us about your return{order}. I am sorry the item was not right. "
              "I have raised a return request and a pickup will be scheduled within 2 working days. "
              "Please keep the item packed and ready.\n\nRegards,\nSupport Team",
}

_ORDER_NUMBER = re.compile(r"\bORD-\d+\b")   # order numbers look like ORD-1042


def draft_reply(queue, customer, text):
    """Fill the queue's template with the customer's name and, if the ticket has one, the order number."""
    found = _ORDER_NUMBER.search(text)
    order = f" for order {found.group(0)}" if found else ""
    return TEMPLATES[queue].format(name=customer, order=order)


def edit_amount(draft, final):
    """How much the agent changed the draft: 0.0 = sent unchanged, 1.0 = rewritten completely."""
    return round(1 - SequenceMatcher(None, draft, final).ratio(), 3)
