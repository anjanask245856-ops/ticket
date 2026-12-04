"""TicketRouter: start here.

    streamlit run app.py

This file only decides which screen to show. The screens are in the screens
folder and the real work is done in the core folder. README.md has a map.
"""
import subprocess
import sys
from pathlib import Path

try:
    import streamlit as st
    from streamlit import runtime

    from core.database import get_threshold, helpdesk_db
    from core.dataset import DatasetError, load_tickets
    from screens.customer import show_customer
    from screens.dashboard import show_dashboard
    from screens.evaluation import show_evaluation
    from screens.inbox import show_inbox, show_manager_inboxes
    from screens.login import show_login
    from screens.review_study import show_review_study
    from screens.sidebar import show_sidebar
except ImportError as missing:
    raise SystemExit(f"A library is missing ({missing.name}). Install everything with:\n"
                     "  pip install -r requirements.txt")


def main():
    st.set_page_config(page_title="TicketRouter", layout="wide")

    try:
        load_tickets()   # stop early, with a clear message, if the example tickets cannot be used
    except DatasetError as problem:
        st.error(f"Problem with data/tickets.csv: {problem}")
        return

    con = helpdesk_db()
    user = st.session_state.get("user")
    if user is None:
        show_login(con)
        return

    page = show_sidebar(con, user)
    if user["default_password"]:
        st.warning("This account still uses its starting password. Change it from the sidebar.")

    if user["role"] == "customer":
        show_customer(con, user)
    elif page == "Review study":
        show_review_study(user, get_threshold(con))
    elif user["role"] == "agent":
        show_inbox(con, user["department"], user)
    elif page == "Inboxes":
        show_manager_inboxes(con, user)
    elif page == "Evaluation":
        show_evaluation()
    else:
        show_dashboard(con)


if runtime.exists():
    # Started the normal way: streamlit run app.py
    main()
elif __name__ == "__main__":
    # Started with "python app.py" or the Run button: open the app with Streamlit.
    print("Starting TicketRouter in your browser. Press Ctrl+C here to stop it.")
    try:
        subprocess.run([sys.executable, "-m", "streamlit", "run", str(Path(__file__).resolve()), *sys.argv[1:]])
    except KeyboardInterrupt:
        pass
