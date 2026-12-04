"""Evaluation: is the classifier better than the keyword baseline?

Uses stratified 5-fold cross-validation. The tickets are split into 5 parts with the
same mix of queues. The classifier trains on 4 parts and is tested on the 5th, five
times, so every ticket is predicted by a model that never saw it.

The result is worked out once and remembered until tickets.csv changes.
"""
import io
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import StratifiedKFold, cross_val_predict

from config import CV_FOLDS, DEFAULT_THRESHOLD, QUEUES, RANDOM_SEED, THRESHOLD_STEPS
from core.baseline import keyword_route
from core.classifier import build_model
from core.dataset import load_tickets, tickets_version
from core.priority import get_priority


@dataclass(frozen=True)
class Evaluation:
    """Everything the evaluation produces. Treat it as read-only."""
    tickets: pd.DataFrame           # the example tickets
    classes: list                   # queue names, in the order of the probability columns
    probabilities: np.ndarray       # one row per ticket, one column per queue
    confidence: np.ndarray          # highest probability of each ticket
    classifier_queue: pd.Series     # queue chosen by the classifier for each ticket
    keyword_queue: pd.Series        # queue chosen by the keyword baseline for each ticket
    classifier_accuracy: float
    keyword_accuracy: float
    priority_accuracy: float        # priority rules compared with the manual priority labels
    thresholds: pd.DataFrame        # effect of different confidence thresholds
    classifier_report: pd.DataFrame  # precision and recall per queue
    keyword_report: pd.DataFrame


def _per_queue_report(truth, predicted):
    report = classification_report(truth, predicted, labels=QUEUES, output_dict=True, zero_division=0)
    return pd.DataFrame(report).T.loc[QUEUES, ["precision", "recall", "f1-score"]].round(2)


def evaluate(tickets):
    """Run the full comparison on a table of labeled tickets."""
    texts, truth = tickets["text"], tickets["queue"]
    folds = StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_SEED)
    probabilities = cross_val_predict(build_model(), texts, truth, cv=folds, method="predict_proba")
    classes = sorted(truth.unique())
    classifier_queue = pd.Series([classes[i] for i in probabilities.argmax(axis=1)], index=tickets.index)
    confidence = probabilities.max(axis=1)
    keyword_queue = texts.apply(keyword_route)

    rows = []
    for threshold in THRESHOLD_STEPS:
        auto = confidence >= threshold   # tickets the classifier would route by itself
        accuracy = accuracy_score(truth[auto], classifier_queue[auto]) if auto.any() else float("nan")
        rows.append({"threshold": threshold, "sent_to_manual": 1 - auto.mean(), "accuracy_on_auto_routed": accuracy})

    return Evaluation(
        tickets=tickets, classes=classes, probabilities=probabilities, confidence=confidence,
        classifier_queue=classifier_queue, keyword_queue=keyword_queue,
        classifier_accuracy=accuracy_score(truth, classifier_queue),
        keyword_accuracy=accuracy_score(truth, keyword_queue),
        priority_accuracy=accuracy_score(tickets["priority"], texts.apply(get_priority)),
        thresholds=pd.DataFrame(rows),
        classifier_report=_per_queue_report(truth, classifier_queue),
        keyword_report=_per_queue_report(truth, keyword_queue),
    )


@lru_cache(maxsize=1)
def _evaluation_for(version):
    return evaluate(load_tickets())


def get_evaluation():
    """The evaluation of the current tickets.csv. Cross-validation runs only when the file has changed."""
    return _evaluation_for(tickets_version())


@lru_cache(maxsize=1)
def _confusion_png_for(version):
    # Imported here because drawing is only needed on the Evaluation page.
    import matplotlib
    matplotlib.use("Agg")   # draw straight to an image, no window
    from matplotlib.figure import Figure
    from sklearn.metrics import ConfusionMatrixDisplay

    result = _evaluation_for(version)
    figure = Figure(figsize=(13, 5.5))
    axes = figure.subplots(1, 2)
    for axis, predicted, title in ((axes[0], result.keyword_queue, "Keyword baseline"),
                                   (axes[1], result.classifier_queue, "TF-IDF + Logistic Regression")):
        ConfusionMatrixDisplay.from_predictions(result.tickets["queue"], predicted, labels=QUEUES, ax=axis,
                                                cmap="Blues", colorbar=False, xticks_rotation=30)
        axis.set_title(title)
    figure.tight_layout()
    image = io.BytesIO()
    figure.savefig(image, format="png", dpi=150)
    return image.getvalue()


def confusion_png():
    """The two confusion matrices as a PNG image. Drawn once, then reused."""
    return _confusion_png_for(tickets_version())


def text_report(result):
    """The evaluation as plain text, for the terminal (see evaluate.py)."""
    truth = result.tickets["queue"]
    lines = [f"=== Routing accuracy ({len(truth)} tickets) ===",
             f"Keyword baseline : {result.keyword_accuracy:.2%}",
             f"TF-IDF + LogReg  : {result.classifier_accuracy:.2%}",
             "",
             "=== Effect of the confidence threshold ===",
             "threshold | sent to manual | accuracy on auto-routed"]
    for row in result.thresholds.itertuples():
        mark = "  <- default" if row.threshold == DEFAULT_THRESHOLD else ""
        lines.append(f"   {row.threshold:.2f}   |     {row.sent_to_manual:6.1%}     |        {row.accuracy_on_auto_routed:.2%}{mark}")
    lines += ["",
              "=== Per-class precision and recall: classifier ===",
              classification_report(truth, result.classifier_queue, labels=QUEUES, zero_division=0),
              "=== Per-class precision and recall: keyword baseline ===",
              classification_report(truth, result.keyword_queue, labels=QUEUES, zero_division=0),
              "=== Priority rules ===",
              f"Accuracy vs manual priority labels: {result.priority_accuracy:.2%}"]
    return "\n".join(lines)
