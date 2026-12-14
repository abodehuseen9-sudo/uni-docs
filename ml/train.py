"""
train.py
--------
Trains MultinomialNB and LinearSVC classifiers on the generated university document dataset.
Selects the best model using 5-fold stratified cross-validation (F1-macro score).
Saves the winning pipeline (TF-IDF vectorizer + classifier) to ml/model.joblib.
Outputs a detailed training report to results/training_report.txt.
"""

import os
import re
import json
import csv
import numpy as np
from pathlib import Path
from collections import Counter

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split, cross_val_score, StratifiedKFold
from sklearn.metrics import (
    classification_report, confusion_matrix, accuracy_score, f1_score
)
from sklearn.calibration import CalibratedClassifierCV
import joblib

# ─────────────────────────── Paths ───────────────────────────────────────────
WORKSPACE = Path(__file__).parent.parent
DATA_DIR = WORKSPACE / "data"
DATASET_DIR = DATA_DIR / "dataset"
LABELS_CSV = DATA_DIR / "labels.csv"
MODEL_PATH = WORKSPACE / "ml" / "model.joblib"
RESULTS_DIR = WORKSPACE / "results"
REPORT_PATH = RESULTS_DIR / "training_report.txt"

RESULTS_DIR.mkdir(exist_ok=True)


# ─────────────────────────── Text Cleaning ───────────────────────────────────
def clean_text(text: str) -> str:
    """Lowercase, preserve Arabic & English alphanumeric chars, collapse whitespace."""
    text = text.lower()
    text = re.sub(r'[^a-zA-Z0-9\u0600-\u06FF\s]', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


# ─────────────────────────── Data Loading ────────────────────────────────────
def load_dataset():
    """Load all documents and labels from disk using csv.DictReader."""
    if not LABELS_CSV.exists():
        raise FileNotFoundError(
            f"Labels file not found at {LABELS_CSV}. "
            "Run ml/generate_dataset.py first."
        )

    with open(LABELS_CSV, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    texts = []
    category_ids = []
    categories = []

    for row in rows:
        doc_path = DATASET_DIR / row["filename"]
        if doc_path.exists():
            raw = doc_path.read_text(encoding="utf-8")
            texts.append(clean_text(raw))
            category_ids.append(int(row["category_id"]))
            categories.append(row["category"])
        else:
            print(f"  [WARN] Missing file: {doc_path}")

    print(f"✓ Loaded {len(texts)} documents")

    # Show class distribution
    dist = Counter(categories)
    print("  Class distribution:")
    for cat, cnt in sorted(dist.items()):
        print(f"    {cat}: {cnt}")

    return texts, category_ids, categories


# ─────────────────────────── Model Definitions ───────────────────────────────
def build_pipelines():
    """Build TF-IDF + classifier pipelines for each model."""
    tfidf_params = dict(
        ngram_range=(1, 2),
        max_features=35000,
        sublinear_tf=True,
        min_df=2,
        max_df=0.95,
        stop_words="english",
        strip_accents="unicode",
    )

    nb_pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(**tfidf_params)),
        ("clf",   MultinomialNB(alpha=0.1)),
    ])

    # Wrap LinearSVC with calibration to get predict_proba support
    svc_pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(**tfidf_params)),
        ("clf",   CalibratedClassifierCV(LinearSVC(max_iter=2500, C=1.0), cv=3)),
    ])

    return {
        "MultinomialNB":  nb_pipeline,
        "LinearSVC":      svc_pipeline,
    }


# ─────────────────────────── Cross-Validation ────────────────────────────────
def cross_validate_models(pipelines, X, y):
    """Run 5-fold stratified CV for each pipeline, return mean F1-macro scores."""
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_results = {}

    for name, pipeline in pipelines.items():
        print(f"\n  Cross-validating {name} ...")
        scores = cross_val_score(
            pipeline, X, y,
            cv=skf, scoring="f1_macro", n_jobs=-1
        )
        cv_results[name] = scores
        print(f"    CV F1-macro scores: {scores.round(4)}")
        print(f"    Mean: {scores.mean():.4f}  Std: {scores.std():.4f}")

    return cv_results


# ─────────────────────────── Final Evaluation ────────────────────────────────
def evaluate_on_test(pipeline, X_test, y_test, label_names):
    """Return classification metrics on held-out test set."""
    y_pred = pipeline.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    f1 = f1_score(y_test, y_pred, average="macro")
    report = classification_report(y_test, y_pred, target_names=label_names)
    cm = confusion_matrix(y_test, y_pred)
    return {"accuracy": acc, "f1_macro": f1, "report": report, "cm": cm}


# ─────────────────────────── Report Writing ──────────────────────────────────
def write_report(report_path, cv_results, best_name, best_pipeline,
                 test_metrics, label_names, X_train, X_test):
    """Write a comprehensive training report to disk."""
    lines = []
    lines.append("=" * 70)
    lines.append("UNIVERSITY DOCUMENT CLASSIFIER — TRAINING REPORT")
    lines.append("=" * 70)
    lines.append(f"\nDataset Size:  {len(X_train) + len(X_test)} documents")
    lines.append(f"Train Split:   {len(X_train)} documents (80%)")
    lines.append(f"Test Split:    {len(X_test)} documents (20%)")
    lines.append(f"Categories:    {len(label_names)}")
    lines.append(f"\nCategories:\n" + "\n".join(f"  [{i}] {n}" for i, n in enumerate(label_names)))

    lines.append("\n" + "─" * 70)
    lines.append("5-FOLD STRATIFIED CROSS-VALIDATION RESULTS")
    lines.append("─" * 70)
    for name, scores in cv_results.items():
        lines.append(f"\n  {name}:")
        lines.append(f"    Fold scores (F1-macro): {scores.round(4).tolist()}")
        lines.append(f"    Mean F1-macro: {scores.mean():.4f}")
        lines.append(f"    Std Dev:       {scores.std():.4f}")

    lines.append("\n" + "─" * 70)
    lines.append(f"SELECTED MODEL: {best_name}")
    lines.append("─" * 70)

    lines.append("\n" + "─" * 70)
    lines.append("HELD-OUT TEST SET PERFORMANCE (80/20 split)")
    lines.append("─" * 70)
    lines.append(f"\n  Accuracy:    {test_metrics['accuracy']:.4f}")
    lines.append(f"  F1-macro:    {test_metrics['f1_macro']:.4f}")
    lines.append("\nClassification Report:")
    lines.append(test_metrics["report"])

    lines.append("Confusion Matrix:")
    lines.append("  Rows = True labels, Columns = Predicted labels")
    lines.append("  Labels: " + " | ".join(f"[{i}]{n[:8]}" for i, n in enumerate(label_names)))
    cm = test_metrics["cm"]
    for row in cm:
        lines.append("  " + "  ".join(f"{v:4d}" for v in row))

    lines.append("\n" + "=" * 70)
    lines.append(f"Model saved to: {MODEL_PATH}")
    lines.append("=" * 70)

    report_text = "\n".join(lines)
    Path(report_path).write_text(report_text, encoding="utf-8")
    return report_text


# ─────────────────────────── Main ────────────────────────────────────────────
def main():
    print("=" * 60)
    print("TRAINING UNIVERSITY DOCUMENT CLASSIFIER")
    print("=" * 60)

    # Load data
    X, y, categories = load_dataset()
    label_names = [
        "Official Correspondence",
        "Administrative Requests",
        "Meeting Minutes",
        "Academic Documents",
        "Human Resources Documents",
        "Financial Documents",
    ]

    # Train/test split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    print(f"\n✓ Train: {len(X_train)} | Test: {len(X_test)}")

    # Build pipelines
    pipelines = build_pipelines()

    # Cross-validate
    print("\nRunning 5-fold stratified cross-validation ...")
    cv_results = cross_validate_models(pipelines, X_train, y_train)

    # Select best model
    best_name = max(cv_results, key=lambda k: cv_results[k].mean())
    print(f"\n✓ Best model: {best_name} (mean F1-macro: {cv_results[best_name].mean():.4f})")

    # Retrain best model on full training set
    best_pipeline = pipelines[best_name]
    print(f"\nRetraining {best_name} on full training set ...")
    best_pipeline.fit(X_train, y_train)

    # Evaluate on test set
    test_metrics = evaluate_on_test(best_pipeline, X_test, y_test, label_names)
    print(f"\nTest Accuracy: {test_metrics['accuracy']:.4f}")
    print(f"Test F1-macro: {test_metrics['f1_macro']:.4f}")
    print("\n" + test_metrics["report"])

    # Save model
    MODEL_PATH.parent.mkdir(exist_ok=True)
    joblib.dump(best_pipeline, MODEL_PATH)
    print(f"✓ Model saved to {MODEL_PATH}")

    # Save metadata alongside model
    meta = {
        "best_model": best_name,
        "cv_scores": {k: v.tolist() for k, v in cv_results.items()},
        "test_accuracy": test_metrics["accuracy"],
        "test_f1_macro": test_metrics["f1_macro"],
        "label_names": label_names,
    }
    meta_path = WORKSPACE / "ml" / "model_meta.json"
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"✓ Model metadata saved to {meta_path}")

    # Write report
    report_text = write_report(
        REPORT_PATH, cv_results, best_name, best_pipeline,
        test_metrics, label_names, X_train, X_test
    )
    print(f"\n✓ Training report saved to {REPORT_PATH}")
    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
