"""
evaluate.py
-----------
Comprehensive evaluation comparing the trained ML model (MultinomialNB/LinearSVC)
against the rule-based KeywordClassifier baseline on the university document dataset.

Outputs:
  - results/evaluation_report.txt
  - results/confusion_matrix.png
"""

import os
import re
import csv
import json
from pathlib import Path
import numpy as np
import joblib
from PIL import Image, ImageDraw, ImageFont

from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score, f1_score, precision_recall_fscore_support

from baseline_keywords import KeywordClassifier

WORKSPACE = Path(__file__).parent.parent
DATA_DIR = WORKSPACE / "data"
DATASET_DIR = DATA_DIR / "dataset"
LABELS_CSV = DATA_DIR / "labels.csv"
MODEL_PATH = WORKSPACE / "ml" / "model.joblib"
RESULTS_DIR = WORKSPACE / "results"
EVAL_REPORT_PATH = RESULTS_DIR / "evaluation_report.txt"
CM_IMAGE_PATH = RESULTS_DIR / "confusion_matrix.png"

RESULTS_DIR.mkdir(exist_ok=True)

CATEGORIES = [
    "Official Correspondence",
    "Administrative Requests",
    "Meeting Minutes",
    "Academic Documents",
    "Human Resources Documents",
    "Financial Documents",
]


def clean_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r'[^a-z0-9\s]', ' ', text)
    return re.sub(r'\s+', ' ', text).strip()


def load_dataset():
    if not LABELS_CSV.exists():
        raise FileNotFoundError(f"Labels file not found at {LABELS_CSV}")

    with open(LABELS_CSV, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    texts = []
    raw_texts = []
    category_ids = []
    categories = []

    for row in rows:
        doc_path = DATASET_DIR / row["filename"]
        if doc_path.exists():
            raw = doc_path.read_text(encoding="utf-8")
            raw_texts.append(raw)
            texts.append(clean_text(raw))
            category_ids.append(int(row["category_id"]))
            categories.append(row["category"])

    return texts, raw_texts, category_ids, categories


def render_confusion_matrix_image(cm, labels, output_path):
    """Draw a professional confusion matrix heatmap using PIL."""
    cell_size = 90
    margin_left = 220
    margin_top = 80
    margin_bottom = 60
    margin_right = 60
    n = len(labels)

    width = margin_left + n * cell_size + margin_right
    height = margin_top + n * cell_size + margin_bottom

    img = Image.new("RGB", (width, height), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)

    # Title
    draw.text((margin_left, 25), "Confusion Matrix — AI Document Classification", fill=(15, 23, 42))

    max_val = max(1, cm.max())

    for i in range(n):
        # Y-axis labels (True)
        lbl = labels[i]
        draw.text((20, margin_top + i * cell_size + cell_size // 2 - 6), lbl[:24], fill=(30, 41, 59))

        for j in range(n):
            val = cm[i, j]
            # Color intensity: 0 -> white (#ffffff), max_val -> dark slate/indigo
            intensity = val / max_val
            # Slate monochrome heatmap
            r = int(248 - intensity * (248 - 15))
            g = int(250 - intensity * (250 - 23))
            b = int(252 - intensity * (252 - 42))

            x0 = margin_left + j * cell_size
            y0 = margin_top + i * cell_size
            x1 = x0 + cell_size
            y1 = y0 + cell_size

            draw.rectangle([x0, y0, x1, y1], fill=(r, g, b), outline=(226, 232, 240))

            text_color = (255, 255, 255) if intensity > 0.5 else (15, 23, 42)
            val_str = str(val)
            draw.text((x0 + cell_size // 2 - 6, y0 + cell_size // 2 - 8), val_str, fill=text_color)

    # X-axis labels (Predicted)
    for j in range(n):
        lbl = labels[j]
        short_lbl = lbl.split()[0][:6]
        draw.text((margin_left + j * cell_size + 15, margin_top + n * cell_size + 15), short_lbl, fill=(71, 85, 105))

    draw.text((margin_left + (n * cell_size) // 2 - 50, margin_top + n * cell_size + 38), "Predicted Class", fill=(15, 23, 42))
    draw.text((20, margin_top - 25), "True Class", fill=(15, 23, 42))

    img.save(output_path)
    print(f"✓ Confusion matrix chart saved to {output_path}")


def main():
    print("=" * 65)
    print("EVALUATING DOCUMENT CLASSIFIERS (ML vs Keyword Baseline)")
    print("=" * 65)

    texts, raw_texts, y, categories = load_dataset()

    indices = list(range(len(texts)))
    train_idx, test_idx = train_test_split(indices, test_size=0.2, random_state=42, stratify=y)

    X_test_clean = [texts[i] for i in test_idx]
    X_test_raw = [raw_texts[i] for i in test_idx]
    y_test = [y[i] for i in test_idx]

    # 1. Load ML Model
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Trained model not found at {MODEL_PATH}. Run ml/train.py first.")

    ml_model = joblib.load(MODEL_PATH)
    y_pred_ml = ml_model.predict(X_test_clean)

    ml_acc = accuracy_score(y_test, y_pred_ml)
    ml_f1 = f1_score(y_test, y_pred_ml, average="macro")
    ml_report = classification_report(y_test, y_pred_ml, target_names=CATEGORIES)
    ml_cm = confusion_matrix(y_test, y_pred_ml)

    # 2. Evaluate Baseline Keyword Classifier
    baseline_clf = KeywordClassifier()
    # Baseline predicts category name from raw text
    y_pred_baseline = []
    for raw in X_test_raw:
        res = baseline_clf.predict_with_scores(raw)
        pred_name = res["predicted_category"]
        pred_id = CATEGORIES.index(pred_name)
        y_pred_baseline.append(pred_id)

    base_acc = accuracy_score(y_test, y_pred_baseline)
    base_f1 = f1_score(y_test, y_pred_baseline, average="macro")
    base_report = classification_report(y_test, y_pred_baseline, target_names=CATEGORIES, zero_division=0)
    base_cm = confusion_matrix(y_test, y_pred_baseline)

    # 3. Print Comparison
    print("\n--- PERFORMANCE COMPARISON ---")
    print(f"{'Classifier':<32} | {'Accuracy':<10} | {'Macro F1':<10}")
    print("-" * 58)
    print(f"{'ML Model (Joblib / TF-IDF + Clf)':<32} | {ml_acc*100:>8.2f}% | {ml_f1*100:>8.2f}%")
    print(f"{'Keyword Baseline (Rule-based)':<32} | {base_acc*100:>8.2f}% | {base_f1*100:>8.2f}%")
    print("-" * 58)

    # 4. Save Confusion Matrix Image
    render_confusion_matrix_image(ml_cm, CATEGORIES, CM_IMAGE_PATH)

    # 5. Save Evaluation Report
    report_lines = [
        "=" * 70,
        "ACADEMIC DOCUMENT AUTOMATION SYSTEM — MODEL EVALUATION REPORT",
        "=" * 70,
        f"\nEvaluation Set Size: {len(y_test)} documents (20% held-out test split)",
        f"Categories Evaluated: {len(CATEGORIES)}\n",
        "-" * 70,
        "OVERALL COMPARISON",
        "-" * 70,
        f"{'Model':<35} {'Accuracy':<12} {'Macro F1':<12}",
        f"{'ML Pipeline (Trained)':<35} {ml_acc:.4f}       {ml_f1:.4f}",
        f"{'Keyword Baseline (Rule-based)':<35} {base_acc:.4f}       {base_f1:.4f}",
        "\n" + "-" * 70,
        "ML MODEL DETAILED CLASSIFICATION REPORT",
        "-" * 70,
        ml_report,
        "\n" + "-" * 70,
        "KEYWORD BASELINE DETAILED CLASSIFICATION REPORT",
        "-" * 70,
        base_report,
        "\n" + "-" * 70,
        "ML CONFUSION MATRIX",
        "-" * 70,
        "Rows = Ground Truth, Columns = Predicted Class",
    ]
    for row in ml_cm:
        report_lines.append("  " + "  ".join(f"{v:4d}" for v in row))

    report_lines.append("\n" + "=" * 70)
    report_lines.append(f"Confusion Matrix Plot: {CM_IMAGE_PATH}")
    report_lines.append(f"Model File: {MODEL_PATH}")
    report_lines.append("=" * 70)

    EVAL_REPORT_PATH.write_text("\n".join(report_lines), encoding="utf-8")
    print(f"✓ Full evaluation report saved to {EVAL_REPORT_PATH}")
    print("=" * 65)


if __name__ == "__main__":
    main()

