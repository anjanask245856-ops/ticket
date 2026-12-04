"""All the settings of the project in one place.

To change how TicketRouter behaves (queues, threshold, reply times, staff logins),
edit the values in this file. The other files read them from here.
"""
from pathlib import Path

# ---------------------------------------------------------------- where files live
ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
TICKETS_CSV = DATA_DIR / "tickets.csv"   # example tickets: used for training and for evaluation
HELPDESK_DB = DATA_DIR / "helpdesk.db"   # live tickets, accounts, settings (created automatically)
REVIEWS_DB = DATA_DIR / "reviews.db"     # review study results (created automatically)

# ---------------------------------------------------------------- routing
QUEUES = ["Billing", "Delivery", "Technical Support", "Refund", "Return"]   # one queue per department
MANUAL = "Manual triage"      # where a ticket waits when the classifier is not confident
DEFAULT_THRESHOLD = 0.40      # confidence below this sends a ticket to manual triage
PRIORITIES = ["High", "Medium", "Low"]

# ---------------------------------------------------------------- live helpdesk
RESPONSE_HOURS = {"High": 4, "Medium": 24, "Low": 48}   # reply time promised to the customer

# ---------------------------------------------------------------- logins
# Staff accounts created on first run: (username, display name, role, department).
# The starting password is the username followed by 123, for example billing123.
# Each account shows a warning until that password is changed.
STAFF = [
    ("manager", "Helpdesk manager", "manager", None),
    ("billing", "Billing agent", "agent", "Billing"),
    ("delivery", "Delivery agent", "agent", "Delivery"),
    ("technical", "Technical Support agent", "agent", "Technical Support"),
    ("refund", "Refund agent", "agent", "Refund"),
    ("return", "Return agent", "agent", "Return"),
]
MIN_PASSWORD_LENGTH = 8

# Pages each role can open from the sidebar. Customers have a single page.
VIEWS = {
    "customer": [],
    "agent": ["Inbox", "Review study"],
    "manager": ["Dashboard", "Inboxes", "Evaluation", "Review study"],
}

# ---------------------------------------------------------------- evaluation and review study
CV_FOLDS = 5                                             # stratified 5-fold cross-validation
RANDOM_SEED = 42                                         # keeps the evaluation numbers the same on every run
THRESHOLD_STEPS = [0.30, 0.35, 0.40, 0.45, 0.50, 0.60]   # thresholds compared on the Evaluation page
STUDY_GROUPS = {"A": "classifier", "B": "keyword"}       # reviewers only see the letter, not the system
