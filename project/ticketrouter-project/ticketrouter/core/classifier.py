"""The machine learning part: text -> numbers -> queue -> confidence check.

TF-IDF turns each ticket into numbers. Logistic regression learns, from labeled
tickets, which numbers point to which queue, and gives a probability for every
queue. The highest probability is called the confidence.
"""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline


def build_model():
    """An untrained classifier: TF-IDF features followed by logistic regression."""
    return Pipeline([
        # Groups of 3 to 5 letters, so that "refund", "refunds" and "refunded" share features.
        ("tfidf", TfidfVectorizer(lowercase=True, analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)),
        ("classifier", LogisticRegression(C=10, max_iter=1000)),
    ])


def train(texts, queues):
    """Train a classifier on ticket texts and their correct queues."""
    return build_model().fit(texts, queues)


def route_with_confidence(probabilities, classes, threshold):
    """From one ticket's probabilities, return (queue, confidence, needs_manual_triage)."""
    best = probabilities.argmax()
    confidence = float(probabilities[best])
    return classes[best], confidence, confidence < threshold


def classify(model, text, threshold):
    """Route one new ticket with a trained classifier."""
    return route_with_confidence(model.predict_proba([text])[0], list(model.classes_), threshold)
