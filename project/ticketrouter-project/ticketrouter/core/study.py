"""The review study: measures agent edit rate on the example tickets.

Reviewers go through the example tickets and approve or edit each reply draft.
Group A sees drafts based on the classifier, group B drafts based on the keyword
baseline. Comparing the two groups shows which system needs fewer edits.
"""
from datetime import datetime

import pandas as pd

from core.classifier import route_with_confidence
from core.replies import draft_reply, edit_amount


def suggest(evaluation, position, system, threshold):
    """What a system suggests for the ticket at this row: (queue, confidence, needs_manual_triage).

    The classifier's answer comes from cross-validation, so it never saw this ticket in training.
    The keyword baseline has no confidence and never asks for manual triage.
    """
    if system == "classifier":
        return route_with_confidence(evaluation.probabilities[position], evaluation.classes, threshold)
    return evaluation.keyword_queue.iloc[position], None, False


def reviewed_ids(con, reviewer, system):
    """Ticket ids this reviewer has already finished for this system."""
    rows = con.execute("SELECT ticket_id FROM reviews WHERE reviewer=? AND system=?", (reviewer, system))
    return {row["ticket_id"] for row in rows}


def save_review(con, ticket, reviewer, system, suggested, confidence, needs_manual, final_queue, priority, final_reply):
    """Store one finished review. The edit amount compares the system's own draft with the final reply."""
    system_draft = draft_reply(suggested, ticket["customer"], ticket["text"])
    con.execute(
        "INSERT INTO reviews (ticket_id, reviewer, system, predicted, confidence, manual_triage, final_queue, "
        "priority, draft, final_reply, edit_amount, reviewed_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (ticket["ticket_id"], reviewer, system, suggested, confidence, int(needs_manual), final_queue, priority,
         system_draft, final_reply, edit_amount(system_draft, final_reply),
         datetime.now().isoformat(timespec="seconds")))
    con.commit()


def summary(con, tickets):
    """Results per system as a table, or None when nobody has reviewed anything yet."""
    log = pd.read_sql("SELECT * FROM reviews", con)
    if log.empty:
        return None
    correct_queue = tickets.set_index("ticket_id")["queue"]
    log["routed_correctly"] = log["predicted"] == log["ticket_id"].map(correct_queue)
    log["edited"] = log["edit_amount"] > 0
    return log.groupby("system").agg(
        reviewers=("reviewer", "nunique"), reviews=("ticket_id", "count"),
        routing_accuracy=("routed_correctly", "mean"), drafts_edited=("edited", "mean"),
        avg_edit_amount=("edit_amount", "mean"), sent_to_manual=("manual_triage", "mean")).round(3)
