"""Department inbox: open tickets with a reply draft to approve, edit, or move to another department."""
import streamlit as st

from config import MANUAL, QUEUES
from core.database import ticket_code
from core.helpdesk import move_ticket, open_counts, open_tickets, send_reply
from core.replies import draft_reply


def show_inbox(con, department, user):
    st.title(f"{department} inbox")
    st.button("Refresh", key="refresh_inbox", help="Check for new tickets.")
    tickets = open_tickets(con, department)
    if not tickets:
        st.caption("No open tickets in this inbox.")
    for ticket in tickets:
        label = (f"{ticket_code(ticket['id'])}  |  {ticket['priority']} priority  |  "
                 f"{ticket['customer']}: {ticket['text'][:70]}")
        with st.expander(label, expanded=len(tickets) == 1):
            _show_ticket(con, ticket, department, user)


def _show_ticket(con, ticket, department, user):
    st.info(ticket["text"])
    st.caption(f"Received {ticket['created_at']}. "
               f"System suggested {ticket['predicted']} with {ticket['confidence']:.0%} confidence.")
    if department == MANUAL:
        st.warning("The system was not confident about this ticket. Choose the right department.")

    # In manual triage the dropdown starts on the system's best guess; elsewhere on this department.
    start = ticket["predicted"] if department == MANUAL else department
    target = st.selectbox("Department", QUEUES, index=QUEUES.index(start), key=f"dept_{ticket['id']}")

    if target != department:
        if st.button(f"Move to {target}", key=f"move_{ticket['id']}"):
            move_ticket(con, ticket["id"], target)
            st.rerun()
    else:
        draft = draft_reply(department, ticket["customer"], ticket["text"])
        final = st.text_area("Reply draft (edit if needed)", draft, height=200, key=f"reply_{ticket['id']}")
        if st.button("Approve and send to customer", type="primary", key=f"send_{ticket['id']}"):
            send_reply(con, ticket, final, user["username"])
            st.rerun()


def show_manager_inboxes(con, user):
    """The manager can open any inbox. Manual triage is listed first because it needs a decision."""
    counts = open_counts(con)
    department = st.selectbox("Inbox", [MANUAL] + QUEUES,
                              format_func=lambda name: f"{name} ({counts.get(name, 0)} open)")
    show_inbox(con, department, user)
