"""
tests/test_metadata.py
----------------------
Unit and integration tests for MetadataExtractor service.
"""
import pytest
from app.services.metadata_extractor import MetadataExtractor


def test_extract_document_number():
    extractor = MetadataExtractor()
    assert extractor.extract_document_number("Reference: DOC-2026-1042\nDate: 2026-05-10") == "DOC-2026-1042"
    assert extractor.extract_document_number("Ref No: ADM-9024\nOfficial document") == "ADM-9024"
    assert extractor.extract_document_number("رقم القيد: UNI/2026/88\nكتاب رسمي") == "UNI/2026/88"


def test_extract_dates():
    extractor = MetadataExtractor()
    assert extractor.extract_date("Issued on 2026-10-15 in campus") == "2026-10-15"
    assert extractor.extract_date("Meeting held on 25/04/2026 at hall A") == "2026-04-25"
    assert extractor.extract_date("Letter dated October 12, 2026 for review") == "2026-10-12"


def test_extract_subject():
    extractor = MetadataExtractor()
    text = "University Council\nSubject: Curriculum Modernization for Software Engineering\nDear Colleagues,"
    assert extractor.extract_subject(text) == "Curriculum Modernization for Software Engineering"

    text_ar = "الموضوع: طلب إجازة تفرغ علمي للعام الأكاديمي القادم\nتحية طيبة وبعد"
    assert "طلب إجازة تفرغ علمي" in extractor.extract_subject(text_ar)


def test_extract_sender_recipient():
    extractor = MetadataExtractor()
    text = (
        "From: Prof. Omar Al-Khatib, Dean of Science\n"
        "To: Department of Computer Science & IT\n"
        "Subject: Lab Equipment Reallocation"
    )
    meta = extractor.extract(text)
    assert "Prof. Omar Al-Khatib" in (meta['sender'] or '')
    assert "Department of Computer Science" in (meta['recipient'] or '')


def test_extract_department():
    extractor = MetadataExtractor()
    assert extractor.extract_department("Department of Human Resources matters") == "Computer Engineering - Al-Nahrain University"
    assert extractor.extract_department("Faculty of Engineering laboratory upgrade") == "Computer Engineering - Al-Nahrain University"
    assert extractor.extract_department("Financial budget statement") == "Computer Engineering - Al-Nahrain University"


def test_extract_keywords():
    extractor = MetadataExtractor()
    text = "Artificial intelligence robotics research laboratory grant funding university computing algorithms"
    kw = extractor.extract_keywords(text, top_n=5)
    assert len(kw) <= 5
    assert any(w in kw for w in ['intelligence', 'robotics', 'laboratory', 'computing', 'algorithms', 'grant'])


def test_full_pipeline_extraction():
    extractor = MetadataExtractor()
    sample_letter = (
        "COUNCIL OF HIGHER EDUCATION\n"
        "Ref: ACAD-2026-440\n"
        "Date: 2026-11-20\n"
        "From: Office of Academic Affairs\n"
        "To: Faculty of Engineering\n"
        "Subject: ABET Accreditation Renewal Evaluation Schedule\n\n"
        "The institutional accreditation review committee will visit laboratories and review capstone projects."
    )
    res = extractor.extract(sample_letter)
    assert res['document_number'] == 'ACAD-2026-440'
    assert res['date'] == '2026-11-20'
    assert 'Accreditation' in res['subject']
    assert 'Academic Affairs' in res['sender']
    assert 'Engineering' in res['recipient']
    assert res['keywords'] != ''

