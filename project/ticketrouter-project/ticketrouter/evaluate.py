"""Print the evaluation report in the terminal and save the confusion matrix image.

    python evaluate.py

The same results are shown inside the app on the manager's Evaluation page.
"""
from config import ROOT
from core.dataset import DatasetError
from core.evaluation import confusion_png, get_evaluation, text_report

if __name__ == "__main__":
    try:
        print(text_report(get_evaluation()))
    except DatasetError as problem:
        raise SystemExit(f"Problem with data/tickets.csv: {problem}")
    image_file = ROOT / "confusion_matrix.png"
    image_file.write_bytes(confusion_png())
    print(f"\nSaved {image_file.name}")
