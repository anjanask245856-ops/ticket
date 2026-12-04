"""Customer page: send an enquiry, get an instant acknowledgement, follow your own tickets."""
import streamlit as st

from config import MANUAL
from core.database import ticket_code
from core.helpdesk import create_ticket, customer_tickets


def show_customer(con, user):
    st.title("Contact support")
    with st.form("new_ticket", clear_on_submit=True):
        message = st.text_area("How can we help?", height=140, key="enquiry",
                               placeholder="Example: My order ORD-2011 has not arrived and I need it urgently.")
        sent = st.form_submit_button("Send enquiry", type="primary")
    if sent:
        if len(message.strip()) < 10:
            st.error("Please describe the problem in a sentence or two.")
        else:
            # Everything automatic happens inside create_ticket (see core/helpdesk.py).
            st.session_state["last_ack"] = create_ticket(con, user, message.strip())
    if "last_ack" in st.session_state:
        st.success(st.session_state["last_ack"])

    st.divider()
    st.subheader("My tickets")
    st.button("Refresh", key="refresh_tickets", help="Check for new replies.")
    tickets = customer_tickets(con, user["username"])
    if not tickets:
        st.caption("You have not sent any enquiries yet.")
    for position, ticket in enumerate(tickets):
        team = "Under review" if ticket["department"] == MANUAL else ticket["department"]
        label = f"{ticket_code(ticket['id'])}  |  {ticket['status']}  |  {team}  |  {ticket['priority']} priority"
        with st.expander(label, expanded=position == 0):
            st.caption(f"Sent {ticket['created_at']}")
            st.write(ticket["text"])
            if ticket["final_reply"]:
                st.info(ticket["final_reply"])
            else:
                st.caption("Our team is working on this. The reply will appear here.")
