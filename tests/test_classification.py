"""
tests/test_classification.py
----------------------------
Automated unit and integration tests for AI document classification pipeline.
"""
import pytest
from app.services.classifier import DocumentClassifier, CATEGORY_MAP


def test_classifier_loads_model():
    clf = DocumentClassifier.get_instance()
    assert clf is not None


def test_classify_official_correspondence():
    text = (
        "UNIVERSITY OF ADMINISTRATIVE EXCELLENCE\n"
        "Reference: CORR-2026-901\n"
        "Official Notification and Formal Letter\n"
        "We hereby write to officially notify your esteemed department of the administrative directives "
        "issued by the university presidency regarding compliance and protocols. Sincerely, The Administration."
    )
    clf = DocumentClassifier.get_instance()
    res = clf.predict(text)
    assert res['category_id'] == 1
    assert res['category_name'] == 'Official Correspondence'
    assert res['confidence'] > 0.5
    assert 'all_scores' in res


def test_classify_meeting_minutes():
    text = (
        "Minutes of the 45th Academic Senate Meeting.\n"
        "The chairperson called the session to order at 10:00 AM. Quorum was achieved with 22 attendees present. "
        "Agenda items were thoroughly discussed including faculty appointments. Resolutions were voted on unanimously."
    )
    clf = DocumentClassifier.get_instance()
    res = clf.predict(text)
    assert res['category_id'] == 3
    assert res['category_name'] == 'Meeting Minutes'
    assert res['confidence'] > 0.5


def test_classify_financial_documents():
    text = (
        "Fiscal Year 2026 Invoice and Budget Reconciliation.\n"
        "Voucher No: FIN-9912. Total expenditure amounting to $34,500. Payment released via accounts payable. "
        "Budget allocation and external audit compliance verified by the financial comptroller."
    )
    clf = DocumentClassifier.get_instance()
    res = clf.predict(text)
    assert res['category_id'] == 6
    assert res['category_name'] == 'Financial Documents'
    assert res['confidence'] > 0.5


def test_classify_academic_documents():
    text = (
        "Official Academic Transcript and Degree Certification.\n"
        "Student ID: 20210045. Cumulative Grade Point Average (GPA): 3.82. "
        "The registrar hereby certifies that the student has fulfilled all course credit curriculum requirements."
    )
    clf = DocumentClassifier.get_instance()
    res = clf.predict(text)
    assert res['category_id'] == 4
    assert res['category_name'] == 'Academic Documents'
    assert res['confidence'] > 0.5


def test_classify_administrative_requests():
    text = (
        "Application for Annual Leave and Resource Requisition.\n"
        "I hereby submit this formal request for permission and approval to procure lab equipment. "
        "Kindly review this requisition application and grant approval."
    )
    clf = DocumentClassifier.get_instance()
    res = clf.predict(text)
    assert res['category_id'] == 2
    assert res['category_name'] == 'Administrative Requests'
    assert res['confidence'] > 0.5


def test_classify_hr_documents():
    text = (
        "Full-Time Employment Contract and Compensation Agreement.\n"
        "Human Resources Department hereby offers this appointment for the position of Senior Lecturer. "
        "Annual salary, health insurance benefits, and probationary review conditions are detailed herein."
    )
    clf = DocumentClassifier.get_instance()
    res = clf.predict(text)
    assert res['category_id'] == 5
    assert res['category_name'] == 'Human Resources Documents'
    assert res['confidence'] > 0.5


def test_classify_short_or_empty_text():
    clf = DocumentClassifier.get_instance()
    res_empty = clf.predict("")
    assert res_empty['category_id'] == 1
    assert res_empty['confidence'] == 0.0

    res_short = clf.predict("Hello doc")
    assert res_short['confidence'] == 0.0

