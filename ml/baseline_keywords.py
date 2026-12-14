"""
baseline_keywords.py
--------------------
Rule-based keyword classifier for university document categories.
Used as a baseline comparison against the ML models in evaluate.py.

No training required — classifies documents by counting domain-specific
keyword matches per category and selecting the highest scorer.
"""

import re
from collections import defaultdict
from typing import List, Dict, Optional
import numpy as np

# ─────────────────────────── Keyword Banks ───────────────────────────────────

CATEGORY_KEYWORDS: Dict[str, List[str]] = {
    "Official Correspondence": [
        "hereby", "official", "correspondence", "letter", "notify", "notification",
        "formal", "formally", "communiqué", "memorandum", "memoranda", "memo",
        "undersigned", "esteemed", "department", "directives", "issued", "authority",
        "administration", "administrative", "institutional", "compliance", "protocols",
        "office", "policy", "policies", "govern", "authorize", "authorized",
        "sincerely", "respectfully", "regards", "dear", "addressed", "recipient",
        "sender", "communication", "communicated", "reference", "ref", "circular",
        "mandate", "directive", "instruction", "issued", "notice", "official notice",
        "university", "faculty", "dean", "president", "vice president",
        "announcement", "herein", "hereafter", "aforementioned", "supersedes",
        "cc", "copy", "acknowledge", "receipt", "transmittal",
    ],

    "Administrative Requests": [
        "request", "application", "permission", "leave", "approval", "approve",
        "apply", "applying", "submitted", "submit", "submitting", "applicant",
        "requesting", "kindly", "please", "grant", "authorize", "authorization",
        "procurement", "booking", "reservation", "access", "travel", "maintenance",
        "budget", "reallocation", "support", "staff", "hiring", "personnel",
        "justification", "required", "requirement", "necessary", "urgency",
        "deadline", "priority", "expedite", "favorable", "consideration",
        "documentation", "supporting", "documents", "attached", "attachment",
        "endorsement", "endorsed", "departmental", "supervisor", "head",
        "form", "application form", "procedure", "process", "workflow",
        "approved", "denied", "pending", "under review", "processing",
        "entitlement", "allowance", "benefit", "request form", "ref no",
    ],

    "Meeting Minutes": [
        "minutes", "meeting", "attendees", "agenda", "decisions", "quorum",
        "chairperson", "chair", "secretary", "recorder", "attendee", "absent",
        "apologies", "present", "venue", "session", "convened", "adjourned",
        "proceedings", "motion", "voted", "unanimously", "resolved", "tabled",
        "deferred", "approved", "action items", "next meeting", "follow up",
        "discussion", "debate", "proposal", "presented", "introduced",
        "committee", "sub-committee", "board", "council", "panel",
        "opening", "closing", "quorum achieved", "minutes approved",
        "agenda items", "agenda adopted", "floor", "members", "input",
        "remarks", "summary", "recorded", "distributed", "circulated",
        "signed", "endorsed", "ratified", "minute book",
    ],

    "Academic Documents": [
        "transcript", "grade", "grades", "enrollment", "enroll", "enrolled",
        "curriculum", "academic", "course", "courses", "credit", "credits",
        "semester", "academic year", "gpa", "cumulative", "degree", "diploma",
        "student", "student id", "registrar", "faculty", "program",
        "bachelor", "master", "doctorate", "phd", "honors", "dean list",
        "graduation", "graduate", "undergraduate", "freshman", "sophomore",
        "junior", "senior", "full-time", "part-time", "standing",
        "probation", "suspension", "academic standing", "advising",
        "advisor", "certificate", "certification", "excellence",
        "performance", "exam", "examination", "assessment", "grading",
        "scholarship", "financial aid", "tuition", "registration",
        "course code", "syllabus", "lecture", "lab", "laboratory",
    ],

    "Human Resources Documents": [
        "employee", "contract", "salary", "hire", "hired", "hiring",
        "termination", "terminate", "hr", "human resources", "personnel",
        "position", "appointment", "appointed", "promotion", "promoted",
        "performance", "review", "evaluation", "rating", "assessment",
        "leave", "annual leave", "sick leave", "resignation", "resign",
        "redundancy", "layoff", "dismissal", "disciplinary", "misconduct",
        "job", "role", "duties", "responsibilities", "employment",
        "employer", "onboarding", "offboarding", "benefits", "compensation",
        "payroll", "deduction", "bonus", "increment", "allowance",
        "probationary", "confirmation", "notice period", "handover",
        "confidentiality", "non-disclosure", "conduct", "policy",
        "emp id", "employee id", "staff", "workforce", "headcount",
        "labor", "labour", "statutory", "entitlement",
    ],

    "Financial Documents": [
        "invoice", "budget", "payment", "financial", "expenditure", "fund",
        "funds", "fiscal", "year", "quarter", "allocated", "allocation",
        "expense", "expenses", "cost", "costs", "revenue", "income",
        "purchase", "procurement", "purchase order", "vendor", "supplier",
        "invoice number", "amount", "total", "subtotal", "tax", "vat",
        "due", "overdue", "payment terms", "net", "gross", "balance",
        "debit", "credit", "account", "bank", "transfer", "wire",
        "audit", "auditor", "reconciliation", "discrepancy", "findings",
        "report", "financial report", "budget report", "utilization",
        "remaining", "spent", "disbursed", "reimburse", "reimbursement",
        "quotation", "quote", "bid", "tender", "contract value",
        "capital", "operating", "grant", "endowment", "treasury",
    ],
}

# Pre-compile category keyword sets (lowercased) for fast lookup
_CATEGORY_KEYWORD_SETS: Dict[str, set] = {
    cat: set(kw.lower() for kw in kws)
    for cat, kws in CATEGORY_KEYWORDS.items()
}

CATEGORY_ORDER = list(CATEGORY_KEYWORDS.keys())


# ─────────────────────────── Classifier Class ────────────────────────────────

class KeywordClassifier:
    """
    Rule-based classifier that assigns a document to a category by counting
    how many category-specific keywords appear in the document text.

    The category with the highest keyword hit-count wins. Ties are broken
    by the natural ordering of CATEGORY_ORDER.
    """

    def _score_text(self, text: str) -> Dict[str, float]:
        """
        Return a raw score dict {category_name: float} for a single document.
        Score = number of unique keyword matches / total keywords in category.
        """
        tokens = set(re.findall(r'\b[a-z][a-z0-9\s]*[a-z0-9]\b|[a-z]+', text.lower()))
        scores: Dict[str, float] = {}
        for cat, kw_set in _CATEGORY_KEYWORD_SETS.items():
            hits = len(tokens & kw_set)
            scores[cat] = hits / max(len(kw_set), 1)
        return scores

    def predict(self, texts: List[str]) -> List[str]:
        """
        Predict category name for each text in the list.

        Parameters
        ----------
        texts : list of str

        Returns
        -------
        list of str  — predicted category names
        """
        predictions = []
        for text in texts:
            scores = self._score_text(text)
            predicted = max(scores, key=lambda k: scores[k])
            predictions.append(predicted)
        return predictions

    def predict_proba(self, texts: List[str]) -> np.ndarray:
        """
        Return a probability matrix of shape (n_samples, n_classes).
        Scores are normalized across categories so they sum to 1.

        Parameters
        ----------
        texts : list of str

        Returns
        -------
        np.ndarray of shape (len(texts), len(CATEGORY_ORDER))
        """
        proba_matrix = []
        for text in texts:
            scores = self._score_text(text)
            score_vec = np.array([scores[cat] for cat in CATEGORY_ORDER], dtype=float)
            total = score_vec.sum()
            if total == 0:
                # Uniform distribution if no keywords found
                score_vec = np.ones(len(CATEGORY_ORDER)) / len(CATEGORY_ORDER)
            else:
                score_vec = score_vec / total
            proba_matrix.append(score_vec)
        return np.array(proba_matrix)

    def predict_with_scores(self, text: str) -> dict:
        """
        Return detailed prediction for a single text, including per-category scores.

        Returns
        -------
        dict with keys: predicted_category, confidence, all_scores
        """
        scores = self._score_text(text)
        total = sum(scores.values())
        if total == 0:
            normalized = {cat: 1.0 / len(scores) for cat in scores}
        else:
            normalized = {cat: v / total for cat, v in scores.items()}

        predicted = max(scores, key=lambda k: scores[k])
        return {
            "predicted_category": predicted,
            "confidence": normalized[predicted],
            "all_scores": normalized,
        }

    def get_category_id(self, category_name: str) -> int:
        """Return 0-based integer ID for a category name."""
        return CATEGORY_ORDER.index(category_name)


# ─────────────────────────── Quick Test ──────────────────────────────────────

if __name__ == "__main__":
    clf = KeywordClassifier()

    samples = [
        ("Official Correspondence",
         "We hereby write to formally notify your esteemed department of the following official matter. "
         "This letter is issued under the authority of the university administration."),
        ("Meeting Minutes",
         "Minutes of meeting. Chairperson called the session to order. Quorum was achieved. "
         "Agenda items were discussed. Action items assigned. Next meeting scheduled."),
        ("Financial Documents",
         "Invoice No. FIN-001/2024. Amount due: $15,000. Payment terms: Net 30. "
         "Budget allocated for fiscal year 2024. Expenditure approved by finance office."),
        ("Academic Documents",
         "This official transcript certifies that the student has completed all required credits. "
         "Cumulative GPA: 3.75/4.00. Degree: Bachelor of Science. Semester enrollment confirmed."),
        ("Human Resources Documents",
         "Employment contract for the position of Associate Professor. "
         "Employee ID: EMP-1042. Annual salary: $72,000. HR Department approved the promotion."),
        ("Administrative Requests",
         "I hereby submit this formal request for annual leave approval. "
         "Please grant permission for the requested period. Application submitted to the Dean's office."),
    ]

    print("KeywordClassifier — Sample Predictions")
    print("=" * 55)
    correct = 0
    for true_label, text in samples:
        result = clf.predict_with_scores(text)
        pred = result["predicted_category"]
        conf = result["confidence"]
        status = "✓" if pred == true_label else "✗"
        print(f"{status} True: {true_label:<35} Pred: {pred:<35} Conf: {conf:.2f}")
        if pred == true_label:
            correct += 1

    print(f"\nSample accuracy: {correct}/{len(samples)} = {correct/len(samples):.1%}")
