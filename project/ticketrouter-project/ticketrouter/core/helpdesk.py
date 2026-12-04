"""The live helpdesk: what happens automatically when a customer sends an enquiry.

    enquiry -> classifier picks the queue -> confidence check -> priority rules
            -> acknowledgement to the customer -> reply draft -> department inbox

The screens call the functions in this file; they never touch the database directly.
"""
from datetime import datetime, timedelta

import pandas as pd

from config import MANUAL, QUEUES, RESPONSE_HOURS
from core.classifier import classify, train
from core.database import get_threshold, ticket_code
from core.dataset import load_tickets, tickets_version
from core.priority import get_priority
from core.replies import draft_reply, edit_amount

_trained = {"version": None, "model": None, "size": 0}   # the classifier currently in use


def _now():
    return datetime.now().isoformat(timespec="seconds")


def live_model(con):
    """Return (classifier, number of tickets it learned from).

    It learns from the example tickets plus every live ticket a human has resolved.
    Training is repeated only when that set has changed, not for every enquiry.
    """
    resolved_count, latest_reply = con.execute(
        "SELECT COUNT(*), MAX(replied_at) FROM tickets WHERE status='Resolved'").fetchone()
    version = (tickets_version(), resolved_count, latest_reply)
    if _trained["version"] != version:
        examples = load_tickets()[["text", "queue"]]
        resolved = pd.read_sql("SELECT text, department AS queue FROM tickets WHERE status='Resolved'", con)
        data = pd.concat([examples, resolved[resolved["queue"].isin(QUEUES)]], ignore_index=True)
        _trained.update(version=version, model=train(data["text"], data["queue"]), size=len(data))
    return _trained["model"], _trained["size"]


def acknowledgement(code, customer, department, priority):
    """The automatic message the customer sees straight after sending an enquiry."""
    due = datetime.now() + timedelta(hours=RESPONSE_HOURS[priority])
    team = "our support team for review" if department == MANUAL else f"our {department} team"
    return (f"Hi {customer}, we have received your enquiry. Your ticket number is {code}. "
            f"It has been assigned to {team} with {priority} priority. "
            f"You can expect a reply by {due:%d %b %Y, %I:%M %p}.")


def create_ticket(con, user, text):
    """Handle a new enquiry from start to finish and return the acknowledgement message."""
    model, _ = live_model(con)
    queue, confidence, needs_manual = classify(model, text, get_threshold(con))
    department = MANUAL if needs_manual else queue
    priority = get_priority(text)
    cursor = con.execute(
        "INSERT INTO tickets (created_at, customer, username, text, predicted, confidence, department, priority, "
        "status, draft, auto_routed) VALUES (?,?,?,?,?,?,?,?,'New',?,?)",
        (_now(), user["name"], user["username"], text, queue, confidence, department, priority,
         draft_reply(queue, user["name"], text), int(not needs_manual)))
    message = acknowledgement(ticket_code(cursor.lastrowid), user["name"], department, priority)
    con.execute("UPDATE tickets SET acknowledgement=? WHERE id=?", (message, cursor.lastrowid))
    con.commit()
    return message


def customer_tickets(con, username):
    """One customer's tickets, newest first."""
    return con.execute("SELECT * FROM tickets WHERE username=? ORDER BY id DESC", (username,)).fetchall()


def open_tickets(con, department):
    """Unresolved tickets of one inbox: High priority first, then oldest first."""
    return con.execute(
        "SELECT * FROM tickets WHERE department=? AND status!='Resolved' "
        "ORDER BY CASE priority WHEN 'High' THEN 0 WHEN 'Medium' THEN 1 ELSE 2 END, created_at",
        (department,)).fetchall()


def open_counts(con):
    """Number of unresolved tickets in each inbox, as {inbox name: count}."""
    rows = con.execute("SELECT department, COUNT(*) FROM tickets WHERE status!='Resolved' GROUP BY department")
    return dict(rows.fetchall())


def move_ticket(con, ticket_id, department):
    """Send a ticket to another department's inbox."""
    con.execute("UPDATE tickets SET department=?, status='New' WHERE id=?", (department, ticket_id))
    con.commit()


def send_reply(con, ticket, final_reply, replied_by):
    """Save the approved reply, mark the ticket resolved, and record how much the draft was edited."""
    con.execute(
        "UPDATE tickets SET status='Resolved', final_reply=?, edit_amount=?, replied_at=?, replied_by=? WHERE id=?",
        (final_reply, edit_amount(ticket["draft"], final_reply), _now(), replied_by, ticket["id"]))
    con.commit()


def all_tickets(con):
    """Every live ticket as a table, for the dashboard."""
    return pd.read_sql("SELECT * FROM tickets", con)
