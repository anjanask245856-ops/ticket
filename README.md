# TicketRouter

A support helpdesk that sends each customer enquiry to the right department, sets its
priority, and drafts a reply for an agent to approve. If the system is not sure about
the department, it asks a human.

## Run it

Open a terminal in this folder, then:

```
pip install -r requirements.txt
streamlit run app.py
```

The app opens in your browser at http://localhost:8501. Press Ctrl+C in the terminal to stop it.

Other commands:

```
python app.py         same as "streamlit run app.py" (the Run button in VS Code also works)
python evaluate.py    prints the evaluation report and saves confusion_matrix.png
```

If a command is not recognised, use `python -m pip install -r requirements.txt`
and `python -m streamlit run app.py`.

## Project map

```
ticketrouter/
├── app.py               START HERE. Decides which screen to show.
├── evaluate.py          Prints the evaluation report in the terminal.
├── config.py            All settings: queues, threshold, reply times, staff logins.
├── requirements.txt     The libraries to install.
│
├── data/
│   └── tickets.csv      The 100 example tickets. Open it in Excel to edit.
│
├── core/                THE BRAIN. No screen code in here.
│   ├── dataset.py       Reads and checks tickets.csv.
│   ├── baseline.py      Keyword routing, the simple system we compare against.
│   ├── classifier.py    TF-IDF + logistic regression, and the confidence check.
│   ├── priority.py      Rules that set High, Medium or Low.
│   ├── replies.py       Reply templates, and how much an agent edited a draft.
│   ├── evaluation.py    Cross-validation, accuracy, precision and recall, confusion matrix.
│   ├── helpdesk.py      What happens automatically when a customer sends an enquiry.
│   ├── study.py         The review study that measures edit rate.
│   ├── accounts.py      Sign in, create account, change password.
│   ├── passwords.py     Password hashing.
│   └── database.py      Saving and loading (SQLite).
│
└── screens/             WHAT PEOPLE SEE. One file per screen.
    ├── login.py         Sign-in page.
    ├── sidebar.py       Who is signed in, page menu, sign out.
    ├── customer.py      Customer: send an enquiry, see my tickets.
    ├── inbox.py         Department: open tickets and reply drafts.
    ├── dashboard.py     Manager: live numbers.
    ├── evaluation.py    Manager: classifier against keyword baseline.
    └── review_study.py  Staff: review drafts to measure edit rate.
```

The rule that keeps it simple: files in `screens/` only draw pages and react to clicks.
They call functions in `core/`, which do the actual work.

## How one enquiry travels through the files

| Step | What happens | File |
|---|---|---|
| 1 | Customer types an enquiry and clicks Send | `screens/customer.py` |
| 2 | Text is turned into numbers and the classifier picks a queue | `core/classifier.py` |
| 3 | Confidence is compared with the threshold | `core/classifier.py` |
| 4 | Priority is set by the rules | `core/priority.py` |
| 5 | Acknowledgement is written and the ticket is saved | `core/helpdesk.py` |
| 6 | A reply draft is filled in from the template | `core/replies.py` |
| 7 | The ticket appears in the department's inbox | `screens/inbox.py` |
| 8 | The agent approves or edits the draft; the reply is saved | `core/helpdesk.py` |
| 9 | The customer sees the reply under My tickets | `screens/customer.py` |

## Where to change things

| I want to change... | Edit this |
|---|---|
| The example tickets | `data/tickets.csv` |
| The queues, the threshold, reply times, staff accounts | `config.py` |
| The keywords of the baseline | `KEYWORDS` in `core/baseline.py` |
| The words that make a ticket High or Low priority | `core/priority.py` |
| The wording of the reply drafts | `TEMPLATES` in `core/replies.py` |
| The classifier settings | `build_model` in `core/classifier.py` |
| How a page looks | the matching file in `screens/` |

## Logins

| Username | Starting password | Sees |
|---|---|---|
| `manager` | `manager123` | Dashboard, Inboxes, Evaluation, Review study |
| `billing` | `billing123` | Billing inbox, Review study |
| `delivery` | `delivery123` | Delivery inbox, Review study |
| `technical` | `technical123` | Technical Support inbox, Review study |
| `refund` | `refund123` | Refund inbox, Review study |
| `return` | `return123` | Return inbox, Review study |

Customers create their own account on the sign-in page.
Change each starting password from the sidebar after the first sign-in.
To be signed in as two people at once, open the app in two browser tabs.

## Files the app creates

Both appear in the `data` folder the first time they are needed:

- `helpdesk.db`: live tickets, accounts and settings
- `reviews.db`: review study results

Delete them to start again from empty.

## Note on the login

The login is for a project demo. Passwords are stored as salted hashes, but there is
no HTTPS, password reset or lockout, so do not use it for real customers as it is.
