"""Review study page (staff): approve or edit drafts for the example tickets, to measure edit rate."""
import streamlit as st

from config import MANUAL, QUEUES, STUDY_GROUPS
from core.database import reviews_db
from core.evaluation import get_evaluation
from core.priority import get_priority
from core.replies import draft_reply
from core.study import reviewed_ids, save_review, suggest


def show_review_study(user, threshold):
    st.title("Review study")
    st.caption("This page measures edit rate on the example tickets. Nothing here is sent to a customer.")
    result = get_evaluation()
    tickets = result.tickets

    left, right = st.columns(2)
    reviewer = left.text_input("Reviewer name", user["username"], key="study_reviewer").strip() or user["username"]
    group = right.radio("Draft group", list(STUDY_GROUPS), horizontal=True, key="study_group")
    system = STUDY_GROUPS[group]   # reviewers see only the letter, so they do not know which system it is

    con = reviews_db()
    done = reviewed_ids(con, reviewer, system) & set(tickets["ticket_id"])
    remaining = tickets[~tickets["ticket_id"].isin(done)]
    st.progress(len(done) / len(tickets), text=f"{len(done)} of {len(tickets)} tickets reviewed")
    if remaining.empty:
        st.success("All tickets reviewed for this group.")
        return

    position = remaining.index[0]   # tickets are numbered 0, 1, 2, ... in file order
    ticket = tickets.iloc[position]
    suggested, confidence, needs_manual = suggest(result, position, system, threshold)
    priority = get_priority(ticket["text"])

    st.subheader(f"Ticket {ticket['ticket_id']} from {ticket['customer']}")
    st.info(ticket["text"])
    first, second, third = st.columns(3)
    first.metric("Priority", priority)
    second.metric("Suggested queue", MANUAL if needs_manual else suggested)
    third.metric("Confidence", "n/a" if confidence is None else f"{confidence:.0%}")
    if needs_manual:
        st.warning("Low confidence: this ticket is in the manual queue. Please choose the correct queue.")

    queue = st.selectbox("Queue", QUEUES, index=QUEUES.index(suggested), key=f"q_{ticket['ticket_id']}_{system}")
    final = st.text_area("Reply draft (edit if needed)", draft_reply(queue, ticket["customer"], ticket["text"]),
                         height=220, key=f"d_{ticket['ticket_id']}_{system}_{queue}")
    if st.button("Approve and next", type="primary"):
        save_review(con, ticket, reviewer, system, suggested, confidence, needs_manual, queue, priority, final)
        st.rerun()
