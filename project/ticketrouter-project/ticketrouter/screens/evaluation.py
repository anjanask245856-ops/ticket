"""Evaluation page (manager): classifier against keyword baseline, plus the review study results."""
import pandas as pd
import streamlit as st

from core.database import reviews_db
from core.evaluation import confusion_png, get_evaluation
from core.study import summary


def show_evaluation():
    st.title("Evaluation")
    with st.spinner("Running cross-validation..."):   # only slow the first time; the result is remembered
        result = get_evaluation()
    tickets = result.tickets
    st.caption(f"{len(tickets)} synthetic tickets, tested with stratified 5-fold cross-validation, "
               "so every ticket is predicted by a model that never saw it.")

    first, second, third = st.columns(3)
    first.metric("Keyword baseline accuracy", f"{result.keyword_accuracy:.0%}")
    second.metric("Classifier accuracy", f"{result.classifier_accuracy:.0%}")
    third.metric("Priority rules accuracy", f"{result.priority_accuracy:.0%}")

    st.subheader("Effect of the confidence threshold")
    st.dataframe(pd.DataFrame({
        "Threshold": result.thresholds["threshold"].map("{:.2f}".format),
        "Sent to manual triage": result.thresholds["sent_to_manual"].map("{:.0%}".format),
        "Accuracy on auto-routed tickets": result.thresholds["accuracy_on_auto_routed"].map("{:.0%}".format),
    }), hide_index=True)

    st.subheader("Confusion matrices")
    image = confusion_png()
    st.image(image)
    st.download_button("Download confusion matrix (PNG)", image, "confusion_matrix.png", "image/png")

    st.subheader("Precision and recall by queue")
    left, right = st.columns(2)
    left.write("Classifier")
    left.dataframe(result.classifier_report)
    right.write("Keyword baseline")
    right.dataframe(result.keyword_report)

    st.subheader("Edit-rate study")
    study = summary(reviews_db(), tickets)
    if study is None:
        st.caption("No reviews yet. Reviewers add them from the Review study view.")
    else:
        st.dataframe(study)
        st.caption("drafts_edited = share of drafts changed. avg_edit_amount = how much each draft changed (0 to 1). "
                   "Group A is the classifier and group B is the keyword baseline.")

    st.subheader("Dataset")
    st.download_button("Download the tickets (CSV)", tickets.to_csv(index=False), "tickets.csv", "text/csv")
