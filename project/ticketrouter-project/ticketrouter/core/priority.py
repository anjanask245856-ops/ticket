"""Priority: simple rules that look for signal words in the ticket.

High    the ticket contains an urgent signal
Low     the ticket is a general question
Medium  everything else
"""

HIGH_SIGNALS = ["urgent", "immediately", "asap", "charged twice", "fraud", "without my permission",
                "third time", "at all", "still have not", "did not receive", "never arrived",
                "cannot", "crashes", "wrong city", "two weeks", "nobody came", "rejected"]

LOW_SIGNALS = ["how do i", "how long", "can i", "can you", "could you", "is it possible", "is there",
               "do you", "do i", "what is", "just wondering", "just checking", "when will my package"]


def get_priority(text):
    """Return "High", "Medium" or "Low" for a ticket. High signals win over Low signals."""
    text = text.lower()
    if any(signal in text for signal in HIGH_SIGNALS):
        return "High"
    if any(signal in text for signal in LOW_SIGNALS):
        return "Low"
    return "Medium"
