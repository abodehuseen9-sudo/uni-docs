"""
Tests for Phase 3: Text Extraction (PyMuPDF, python-docx, Tesseract OCR fallback),
Document Upload, Split-Screen Verification, Download, and RBAC Scoping.
"""
import io
import os
import fitz  # PyMuPDF
from PIL import Image, ImageDraw, ImageFont
import docx
import pytest
from flask import url_for

from app.models import Document, DocumentHistory, WorkflowEntry, User, Category
from app.services.text_extraction import TextExtractor
from app.extensions import db


@pytest.fixture
def sample_pdf_bytes():
    """Create a digital PDF with searchable text layer using PyMuPDF."""
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    text = (
        "UNIVERSITY OF ADVANCED SCIENCES\n"
        "Office of the Academic Registrar\n"
        "Reference: REG-2026-9041\n"
        "Date: 15 October 2026\n"
        "Subject: Announcement of Fall Semester Final Examination Schedules\n\n"
        "To: All Department Heads and Faculty Members\n\n"
        "This official memorandum outlines the complete examination timetable for the 2026 Fall term. "
        "All departmental invigilators must ensure attendance records and exam sheets are returned to the "
        "Registrar within 48 hours of exam conclusion.\n\n"
        "Signed: Dr. Marcus Vance, Registrar"
    )
    page.insert_text((50, 72), text, fontsize=12)
    pdf_bytes = doc.write()
    doc.close()
    return pdf_bytes


@pytest.fixture
def sample_scanned_pdf_bytes():
    """
    Create a scanned image PDF (bitmap only, NO digital text layer)
    to test the automatic Tesseract OCR fallback.
    """
    img = Image.new('RGB', (800, 400), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    # Draw high-contrast text on white canvas
    draw.text((30, 40), "OFFICIAL ANNOUNCEMENT", fill=(0, 0, 0))
    draw.text((30, 90), "UNIVERSITY SENATE RESOLUTION 2026", fill=(0, 0, 0))
    draw.text((30, 140), "Approved unanimously by the academic council committee.", fill=(0, 0, 0))
    draw.text((30, 190), "Department: Computer Science", fill=(0, 0, 0))

    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format='PNG')
    img_bytes = img_byte_arr.getvalue()

    # Create PDF and insert image without any text
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    page.insert_image(fitz.Rect(50, 50, 545, 300), stream=img_bytes)
    pdf_bytes = doc.write()
    doc.close()
    return pdf_bytes


@pytest.fixture
def sample_docx_bytes():
    """Create a Word DOCX document with paragraphs and tables."""
    doc = docx.Document()
    doc.add_heading('University Financial Requisition', level=1)
    doc.add_paragraph('Reference: FIN-REQ-8821')
    doc.add_paragraph('Department: Computer Science')
    doc.add_paragraph('Requesting funds for laboratory GPU server equipment purchase.')

    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = 'Item Description'
    table.cell(0, 1).text = 'Estimated Cost (USD)'
    table.cell(1, 0).text = 'Dual GPU Workstation'
    table.cell(1, 1).text = '$4,500'

    docx_io = io.BytesIO()
    doc.save(docx_io)
    return docx_io.getvalue()


# ---------------------------------------------------------------------------
# Unit Tests for TextExtractor Service
# ---------------------------------------------------------------------------

def test_extract_digital_pdf(tmp_path, sample_pdf_bytes):
    """PyMuPDF successfully extracts text from a digital PDF."""
    pdf_path = tmp_path / "digital_test.pdf"
    pdf_path.write_bytes(sample_pdf_bytes)

    extractor = TextExtractor()
    result = extractor.extract(str(pdf_path))

    assert result['method'] == 'pymupdf'
    assert result['page_count'] == 1
    assert 'Announcement of Fall Semester Final Examination Schedules' in result['text']
    assert 'Dr. Marcus Vance' in result['text']
    assert result['error'] is None


def test_extract_docx(tmp_path, sample_docx_bytes):
    """python-docx extracts text from paragraphs and table cells."""
    docx_path = tmp_path / "test_doc.docx"
    docx_path.write_bytes(sample_docx_bytes)

    extractor = TextExtractor()
    result = extractor.extract(str(docx_path))

    assert result['method'] == 'python-docx'
    assert 'University Financial Requisition' in result['text']
    assert 'Dual GPU Workstation' in result['text']
    assert '$4,500' in result['text']
    assert result['error'] is None


def test_ocr_fallback_on_scanned_pdf(tmp_path, sample_scanned_pdf_bytes):
    """
    When PDF has no text layer, TextExtractor automatically falls back to Tesseract OCR.
    """
    scanned_path = tmp_path / "scanned_test.pdf"
    scanned_path.write_bytes(sample_scanned_pdf_bytes)

    extractor = TextExtractor()
    result = extractor.extract(str(scanned_path))

    # Must have triggered OCR fallback
    assert result['method'] == 'tesseract_ocr'
    assert result['page_count'] == 1
    # Check that OCR recognized keywords from the rendered image
    recognized_text = result['text'].upper()
    assert 'ANNOUNCEMENT' in recognized_text or 'RESOLUTION' in recognized_text or 'UNIVERSITY' in recognized_text


def test_extract_unsupported_file(tmp_path):
    """Unsupported file formats return clear error dict."""
    unsupported_path = tmp_path / "archive.xyz"
    unsupported_path.write_bytes(b"dummy data")

    extractor = TextExtractor()
    result = extractor.extract(str(unsupported_path))

    assert result['method'] == 'none'
    assert 'Unsupported' in result['error']


# ---------------------------------------------------------------------------
# Integration Tests: Document Upload and Split-Screen Verification Routes
# ---------------------------------------------------------------------------

def test_document_upload_unauthenticated(client):
    """Unauthenticated users are redirected to login."""
    resp = client.get('/documents/upload')
    assert resp.status_code == 302
    assert '/auth/login' in resp.headers['Location']


def test_document_upload_pdf_success(client, staff_user, app, sample_pdf_bytes):
    """
    Uploading a digital PDF extracts text, creates Document, DocumentHistory,
    and WorkflowEntry, then redirects to the split-screen verification page.
    """
    client.post(
        '/auth/login',
        data={'username': 'staff_test', 'password': 'StaffPass123!'},
        follow_redirects=True,
    )

    data = {
        'file': (io.BytesIO(sample_pdf_bytes), 'exam_schedule_notice.pdf'),
        'title': 'Fall 2026 Examination Schedule Memo',
        'department': 'Computer Engineering - Al-Nahrain University',
        'category_id': 1,
    }

    resp = client.post(
        '/documents/upload',
        data=data,
        content_type='multipart/form-data',
        follow_redirects=False,
    )

    assert resp.status_code == 302
    assert '/documents/' in resp.headers['Location']
    assert '/verify' in resp.headers['Location']

    with app.app_context():
        doc = Document.query.filter_by(title='Fall 2026 Examination Schedule Memo').first()
        assert doc is not None
        assert doc.department == 'Computer Engineering - Al-Nahrain University'
        assert doc.status == 'Pending'
        assert 'Announcement of Fall Semester' in doc.extracted_text

        # Verify audit history
        hist = DocumentHistory.query.filter_by(document_id=doc.id).first()
        assert hist is not None
        assert hist.action == 'uploaded'
        assert 'PyMuPDF' in hist.details

        # Verify workflow entry
        wf = WorkflowEntry.query.filter_by(document_id=doc.id).first()
        assert wf is not None
        assert wf.status == 'Pending'


def test_document_upload_docx_success(client, staff_user, app, sample_docx_bytes):
    """Uploading a DOCX file extracts text from paragraphs and tables."""
    client.post(
        '/auth/login',
        data={'username': 'staff_test', 'password': 'StaffPass123!'},
        follow_redirects=True,
    )

    data = {
        'file': (io.BytesIO(sample_docx_bytes), 'lab_requisition.docx'),
        'title': 'CS Lab GPU Requisition',
        'department': 'Computer Engineering - Al-Nahrain University',
        'category_id': 6,  # Financial Documents
    }

    resp = client.post(
        '/documents/upload',
        data=data,
        content_type='multipart/form-data',
        follow_redirects=False,
    )

    assert resp.status_code == 302
    assert '/verify' in resp.headers['Location']

    with app.app_context():
        doc = Document.query.filter_by(title='CS Lab GPU Requisition').first()
        assert doc is not None
        assert 'Dual GPU Workstation' in doc.extracted_text


def test_split_screen_verification_get(client, staff_user, app):
    """Verification page displays extracted text on one side and editable form on the other."""
    client.post(
        '/auth/login',
        data={'username': 'staff_test', 'password': 'StaffPass123!'},
        follow_redirects=True,
    )

    with app.app_context():
        user = User.query.filter_by(username='staff_test').first()
        doc = Document(
            title='Pending Verification Document',
            uploader_id=user.id,
            department='Computer Engineering - Al-Nahrain University',
            status='Pending',
            extracted_text='Extracted text layer content: Reference REG-2026-01',
            file_path='/dummy/path.pdf'
        )
        db.session.add(doc)
        db.session.commit()
        doc_id = doc.id

    resp = client.get(f'/documents/{doc_id}/verify')
    assert resp.status_code == 200
    assert b'Verify Extracted Document Data' in resp.data
    assert b'Extracted text layer content' in resp.data
    assert b'Document Metadata' in resp.data


def test_split_screen_verification_post_save(client, staff_user, app):
    """
    Submitting the verification form updates the document metadata and
    extracted text, writes a 'verified' history record, and redirects to view.
    """
    client.post(
        '/auth/login',
        data={'username': 'staff_test', 'password': 'StaffPass123!'},
        follow_redirects=True,
    )

    with app.app_context():
        user = User.query.filter_by(username='staff_test').first()
        doc = Document(
            title='Raw Uploaded Doc',
            uploader_id=user.id,
            department='Computer Engineering - Al-Nahrain University',
            status='Pending',
            extracted_text='Original raw text before correction',
            file_path='/dummy/path.pdf'
        )
        db.session.add(doc)
        db.session.commit()
        doc_id = doc.id

    verify_data = {
        'title': 'Corrected Verified Title',
        'document_number': 'REG-2026-9041',
        'document_date': '2026-10-15',
        'category_id': 1,
        'department': 'Computer Engineering - Al-Nahrain University',
        'sender': 'Dr. Marcus Vance',
        'recipient': 'Faculty Members',
        'subject': 'Fall Exam Timetable',
        'keywords': 'examination, fall 2026, registrar',
        'extracted_text': 'Corrected verified text layer content.',
    }

    resp = client.post(f'/documents/{doc_id}/verify', data=verify_data, follow_redirects=True)
    assert resp.status_code == 200
    assert b'Corrected Verified Title' in resp.data

    with app.app_context():
        updated = Document.query.get(doc_id)
        assert updated.title == 'Corrected Verified Title'
        assert updated.document_number == 'REG-2026-9041'
        assert str(updated.document_date) == '2026-10-15'
        assert updated.sender == 'Dr. Marcus Vance'
        assert updated.recipient == 'Faculty Members'
        assert updated.extracted_text == 'Corrected verified text layer content.'

        # Verify audit record
        verified_hist = DocumentHistory.query.filter_by(document_id=doc_id, action='verified').first()
        assert verified_hist is not None


def test_document_view_and_audit_history(client, staff_user, app):
    """Document detail page renders metadata, extracted text preview, and audit history."""
    client.post(
        '/auth/login',
        data={'username': 'staff_test', 'password': 'StaffPass123!'},
        follow_redirects=True,
    )

    with app.app_context():
        user = User.query.filter_by(username='staff_test').first()
        doc = Document(
            title='Audit History Document',
            document_number='HIST-001',
            uploader_id=user.id,
            department='Computer Engineering - Al-Nahrain University',
            status='Approved',
            extracted_text='Full text content for audit view.',
            file_path='/dummy/path.pdf'
        )
        db.session.add(doc)
        db.session.flush()

        h1 = DocumentHistory(document_id=doc.id, action='uploaded', user_id=user.id, details='Uploaded via PyMuPDF')
        h2 = DocumentHistory(document_id=doc.id, action='verified', user_id=user.id, details='Verified by staff')
        db.session.add_all([h1, h2])
        db.session.commit()
        doc_id = doc.id

    resp = client.get(f'/documents/{doc_id}')
    assert resp.status_code == 200
    assert b'Audit History Document' in resp.data
    assert b'HIST-001' in resp.data
    assert b'Uploaded via PyMuPDF' in resp.data
    assert b'Verified by staff' in resp.data


def test_document_download_permission_checks(client, staff_user, admin_user, app, tmp_path):
    """
    Download route:
    - Allowed for uploader or matching department staff
    - Allowed for admin
    - Blocked (403) for non-matching department staff
    """
    # Create an actual physical dummy file to serve
    dummy_file = tmp_path / "actual_document.pdf"
    dummy_file.write_bytes(b"%PDF-1.4 test document body")

    with app.app_context():
        uploader = User.query.filter_by(username='staff_test').first()  # Dept: Computer Engineering - Al-Nahrain University
        doc = Document(
            title='Download Protected Document',
            uploader_id=uploader.id,
            department='Computer Engineering - Al-Nahrain University',
            status='Approved',
            file_path=str(dummy_file)
        )
        db.session.add(doc)
        db.session.commit()
        doc_id = doc.id

    # 1. Matching-department staff (uploader) CAN download
    client.post('/auth/login', data={'username': 'staff_test', 'password': 'StaffPass123!'}, follow_redirects=True)
    resp_staff = client.get(f'/documents/{doc_id}/download')
    assert resp_staff.status_code == 200
    assert resp_staff.data.startswith(b'%PDF-1.4')
    client.get('/auth/logout')

    # 2. Admin CAN download
    client.post('/auth/login', data={'username': 'admin_test', 'password': 'AdminPass123!'}, follow_redirects=True)
    resp_admin = client.get(f'/documents/{doc_id}/download')
    assert resp_admin.status_code == 200
    assert resp_admin.data.startswith(b'%PDF-1.4')
    client.get('/auth/logout')

    # 3. Create another staff in a different department (synthetic legacy value)
    with app.app_context():
        hr_user = User(
            full_name='HR Officer',
            username='hr_officer',
            email='hr_officer@uni.edu',
            role='staff',
            department='Legacy Department',
            status='approved',
            is_active=True,
        )
        hr_user.set_password('HrPass123!')
        db.session.add(hr_user)
        db.session.commit()

    # Other-department staff CANNOT download the private doc -> 403 Forbidden
    client.post('/auth/login', data={'username': 'hr_officer', 'password': 'HrPass123!'}, follow_redirects=True)
    resp_forbidden = client.get(f'/documents/{doc_id}/download')
    assert resp_forbidden.status_code == 403


def test_document_delete_rbac(client, staff_user, admin_user, app, tmp_path):
    """Only administrators can delete documents; staff receives 403."""
    dummy_file = tmp_path / "to_delete.pdf"
    dummy_file.write_bytes(b"temp")

    with app.app_context():
        admin = User.query.filter_by(username='admin_test').first()
        doc = Document(
            title='Document To Delete',
            uploader_id=admin.id,
            status='Pending',
            file_path=str(dummy_file)
        )
        db.session.add(doc)
        db.session.commit()
        doc_id = doc.id

    # Staff attempt -> 403
    client.post('/auth/login', data={'username': 'staff_test', 'password': 'StaffPass123!'}, follow_redirects=True)
    resp_staff = client.post(f'/documents/{doc_id}/delete')
    assert resp_staff.status_code == 403
    client.get('/auth/logout')

    # Admin attempt -> Success 302 redirect to /documents/
    client.post('/auth/login', data={'username': 'admin_test', 'password': 'AdminPass123!'}, follow_redirects=True)
    resp_admin = client.post(f'/documents/{doc_id}/delete', follow_redirects=True)
    assert resp_admin.status_code == 200

    with app.app_context():
        assert Document.query.get(doc_id) is None

