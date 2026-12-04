"""The example tickets.

Reads data/tickets.csv, checks it, and hands it to the rest of the project as a table.
You can open and edit that file in Excel. Keep the same five columns:

    ticket_id, customer, text, queue, priority
"""
from functools import lru_cache

import pandas as pd

from config import CV_FOLDS, PRIORITIES, QUEUES, TICKETS_CSV

COLUMNS = ["ticket_id", "customer", "text", "queue", "priority"]


class DatasetError(Exception):
    """Raised with a plain-English message when tickets.csv cannot be used."""


def tickets_version():
    """Changes whenever tickets.csv is saved. Used so cached results are rebuilt after an edit."""
    try:
        return TICKETS_CSV.stat().st_mtime
    except FileNotFoundError:
        raise DatasetError("the file is missing from the data folder") from None


@lru_cache(maxsize=1)
def _read(version):
    """Read and check the file. Runs again only when the file has changed."""
    table = pd.read_csv(TICKETS_CSV, dtype=str, keep_default_na=False)
    missing = [column for column in COLUMNS if column not in table.columns]
    if missing:
        raise DatasetError(f"missing column(s): {', '.join(missing)}")
    table = table[COLUMNS].apply(lambda column: column.str.strip())
    if (table == "").any().any():
        raise DatasetError("some cells are empty")
    if table["ticket_id"].duplicated().any():
        raise DatasetError("two tickets have the same ticket_id")
    unknown = sorted(set(table["queue"]) - set(QUEUES))
    if unknown:
        raise DatasetError(f"unknown queue(s): {', '.join(unknown)}. Allowed: {', '.join(QUEUES)}")
    unknown = sorted(set(table["priority"]) - set(PRIORITIES))
    if unknown:
        raise DatasetError(f"unknown priority value(s): {', '.join(unknown)}. Allowed: {', '.join(PRIORITIES)}")
    per_queue = table["queue"].value_counts().reindex(QUEUES, fill_value=0)
    if per_queue.min() < CV_FOLDS:
        raise DatasetError(f"every queue needs at least {CV_FOLDS} tickets")
    return table.reset_index(drop=True)


def load_tickets():
    """Return the example tickets as a table, one row per ticket."""
    return _read(tickets_version()).copy()
