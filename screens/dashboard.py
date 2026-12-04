"""Manager dashboard: live numbers for the helpdesk, and the list of accounts."""
import streamlit as st

from config import PRIORITIES
from core.accounts import list_accounts
from core.database import ticket_code
from core.helpdesk import all_tickets, live_model


def show_dashboard(con):
    st.title("Helpdesk dashboard")
    st.button("Refresh", key="refresh_dashboard")
    tickets = all_tickets(con)
    if tickets.empty:
        st.caption("No tickets yet.")
    else:
        _show_numbers(con, tickets)
    st.subheader("Accounts")
    st.dataframe(list_accounts(con), hide_index=True)


def _show_numbers(con, tickets):
    is_open = tickets["status"] != "Resolved"
    resolved = tickets[~is_open]
    routed = tickets["auto_routed"].dropna()   # empty for tickets made by an older version

    first, second, third, fourth = st.columns(4)
    first.metric("Total tickets", len(tickets))
    second.metric("Open", int(is_open.sum()))
    third.metric("Routed automatically", "n/a" if routed.empty else f"{routed.mean():.0%}")
    fourth.metric("Drafts sent unchanged", "n/a" if resolved.empty else f"{(resolved['edit_amount'] == 0).mean():.0%}")

    left, right = st.columns(2)
    left.subheader("Open tickets by department")
    open_by_department = tickets[is_open]["department"].value_counts()
    if open_by_department.empty:
        left.caption("No open tickets right now.")
    else:
        left.bar_chart(open_by_department)
    right.subheader("Tickets by priority")
    by_priority = tickets["priority"].value_counts().reindex(PRIORITIES).fillna(0)
    try:
        right.bar_chart(by_priority, sort=False)   # keep the High, Medium, Low order
    except TypeError:                               # older Streamlit versions have no sort option
        right.bar_chart(by_priority)

    if not resolved.empty:
        agreed = (resolved["predicted"] == resolved["department"]).mean()
        st.write("On resolved tickets, the system's suggested department matched the final department "
                 f"{agreed:.0%} of the time.")
    _, learned_from = live_model(con)
    st.caption(f"The classifier is currently trained on {learned_from} tickets "
               "(the example tickets plus resolved live tickets).")

    table = tickets.assign(ticket=tickets["id"].map(ticket_code))[
        ["ticket", "created_at", "customer", "department", "priority", "status", "replied_by", "confidence", "text"]]
    st.dataframe(table.sort_values("created_at", ascending=False), hide_index=True)
