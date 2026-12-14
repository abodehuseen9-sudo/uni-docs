"""
Tests for Phase 2: Document Generation Wizard, Preview, ReportLab PDF, and python-docx Word Export.
"""
import io
import json
import pytest
from app.models import GeneratedDocument, User
from app.services.pdf_generator import PDFGenerator
from app.services.word_generator import WordGenerator
from app.extensions import db


def test_generation_index_unauthenticated_redirect(client):
    """Unauthenticated users cannot access generation index."""
    resp = client.get('/generation/')
    assert resp.status_code == 302
    assert '/auth/login' in resp.headers['Location']


def test_generation_index_authenticated(client, staff_user):
    """Authenticated staff can view generation template chooser and recent docs."""
    client.post(
        '/auth/login',
        data={'username': 'staff_test', 'password': 'StaffPass123!'},
        follow_redirects=True,
    )
    resp = client.get('/generation/')
    assert resp.status_code == 200
    assert b'Document Generation' in resp.data
    assert b'Official Letter' in resp.data
    assert b'Administrative Request' in resp.data
    assert b'Meeting Minutes' in resp.data


def test_generation_wizard_get_templates(client, staff_user):
    """Wizard displays forms for all valid templates and redirects on invalid ones."""
    client.post(
        '/auth/login',
        data={'username': 'staff_test', 'password': 'StaffPass123!'},
        follow_redirects=True,
    )
    # Valid templates
    for t_type in ['official_letter', 'admin_request', 'meeting_minutes']:
        resp = client.get(f'/generation/new/{t_type}')
        assert resp.status_code == 200
        assert b'Live A4 Preview' in resp.data

    # Invalid template redirects to index
    resp_invalid = client.get('/generation/new/nonexistent_template')
    assert resp_invalid.status_code == 302
    assert '/generation' in resp_invalid.headers['Location']


def test_generation_wizard_save_draft_letter(client, staff_user, app):
    """Submitting official letter form with action_intent='save' creates a Draft."""
    client.post(
        '/auth/login',
        data={'username': 'staff_test', 'password': 'StaffPass123!'},
        follow_redirects=True,
    )

    form_data = {
        'title': 'Test Draft Official Letter',
        'reference_number': 'UNI-ADM-2026-001',
        'date': 'October 17, 2026',
        'from_name': 'Dr. Robert Smith',
        'from_title': 'Department Head',
        'from_dept': 'Computer Engineering - Al-Nahrain University',
        'recipient_name': 'Prof. Alice Walker',
        'recipient_title': 'Dean of Engineering',
        'recipient_dept': 'Faculty of Engineering',
        'subject': 'Laboratory Upgrade Request',
        'body': 'We respectfully request approval for the AI laboratory equipment upgrade.',
        'action_intent': 'save',
    }

    resp = client.post('/generation/new/official_letter', data=form_data, follow_redirects=True)
    assert resp.status_code == 200
    assert b'Test Draft Official Letter' in resp.data

    with app.app_context():
        doc = GeneratedDocument.query.filter_by(title='Test Draft Official Letter').first()
        assert doc is not None
        assert doc.status == 'Draft'
        assert doc.template_type == 'official_letter'
        content = json.loads(doc.content_json)
        assert content['subject'] == 'Laboratory Upgrade Request'
        assert content['from_name'] == 'Dr. Robert Smith'


def test_generation_wizard_approve_admin_request(client, staff_user, app):
    """Submitting admin request with action_intent='approve' creates an Approved doc."""
    client.post(
        '/auth/login',
        data={'username': 'staff_test', 'password': 'StaffPass123!'},
        follow_redirects=True,
    )

    form_data = {
        'title': 'Annual Leave Approval Request',
        'request_type': 'Leave Request',
        'date': 'October 17, 2026',
        'requester_name': 'CS Staff Test',
        'requester_id': 'EMP-9021',
        'requester_dept': 'Computer Engineering - Al-Nahrain University',
        'supervisor_name': 'Dr. Department Chair',
        'details': 'Requesting 5 business days annual leave from Nov 1 to Nov 5.',
        'action_intent': 'approve',
    }

    resp = client.post('/generation/new/admin_request', data=form_data, follow_redirects=True)
    assert resp.status_code == 200
    assert b'Annual Leave Approval Request' in resp.data

    with app.app_context():
        doc = GeneratedDocument.query.filter_by(title='Annual Leave Approval Request').first()
        assert doc is not None
        assert doc.status == 'Approved'
        assert doc.template_type == 'admin_request'


def test_generation_wizard_meeting_minutes(client, staff_user, app):
    """Meeting minutes template creates document with attendees and decisions."""
    client.post(
        '/auth/login',
        data={'username': 'staff_test', 'password': 'StaffPass123!'},
        follow_redirects=True,
    )

    form_data = {
        'title': 'CS Curriculum Committee Q4 Minutes',
        'meeting_title': 'Curriculum Review Committee - 4th Ordinary Session',
        'committee_name': 'Curriculum Review Committee',
        'meeting_date': 'October 17, 2026',
        'location': 'Faculty Board Room & Virtual',
        'chairman_name': 'Prof. John Doe',
        'secretary_name': 'Jane Smith',
        'attendees': 'Prof. John Doe (Chair), Jane Smith (Sec), Dr. Alice Brown, Dr. Robert White',
        'agenda_items': '1. AI Specialization Approval\n2. Graduation Project Guidelines\n3. Lab Equipment',
        'decisions': '1. Approved unanimously.\n2. Revised report submission deadline to Week 14.',
        'action_intent': 'save',
    }

    resp = client.post('/generation/new/meeting_minutes', data=form_data, follow_redirects=True)
    assert resp.status_code == 200

    with app.app_context():
        doc = GeneratedDocument.query.filter_by(title='CS Curriculum Committee Q4 Minutes').first()
        assert doc is not None
        content = json.loads(doc.content_json)
        assert 'AI Specialization' in content['agenda_items']
        assert doc.template_type == 'meeting_minutes'


def test_generation_preview_and_approve(client, staff_user, app):
    """Preview route renders A4 sheet and approve action updates status."""
    client.post(
        '/auth/login',
        data={'username': 'staff_test', 'password': 'StaffPass123!'},
        follow_redirects=True,
    )

    with app.app_context():
        user = User.query.filter_by(username='staff_test').first()
        doc = GeneratedDocument(
            title='Draft Pending Approval',
            template_type='official_letter',
            content_json=json.dumps({
                'title': 'Draft Pending Approval',
                'subject': 'Test Subject',
                'body': 'Test content for approval',
                'recipient_name': 'Dean Smith'
            }),
            creator_id=user.id,
            status='Draft'
        )
        db.session.add(doc)
        db.session.commit()
        doc_id = doc.id

    # View preview
    resp_prev = client.get(f'/generation/{doc_id}/preview')
    assert resp_prev.status_code == 200
    assert b'Draft Pending Approval' in resp_prev.data
    assert b'Approve Document' in resp_prev.data

    # Approve document
    resp_app = client.post(f'/generation/{doc_id}/approve', follow_redirects=True)
    assert resp_app.status_code == 200

    with app.app_context():
        updated = GeneratedDocument.query.get(doc_id)
        assert updated.status == 'Approved'


def test_export_pdf_stream(client, staff_user, app):
    """Export PDF route returns valid PDF byte stream with proper headers."""
    client.post(
        '/auth/login',
        data={'username': 'staff_test', 'password': 'StaffPass123!'},
        follow_redirects=True,
    )

    with app.app_context():
        user = User.query.filter_by(username='staff_test').first()
        doc = GeneratedDocument(
            title='Official Memo PDF Test',
            template_type='official_letter',
            content_json=json.dumps({
                'title': 'Official Memo PDF Test',
                'reference_number': 'REF-2026-99',
                'date': 'October 17, 2026',
                'from_name': 'Vice Chancellor',
                'from_title': 'Vice Chancellor',
                'from_dept': 'Executive Office',
                'recipient_name': 'All Faculty Members',
                'recipient_title': 'Faculty',
                'recipient_dept': 'All Departments',
                'subject': 'Academic Term Schedule',
                'body': 'Please find the approved academic calendar for the forthcoming semester.'
            }),
            creator_id=user.id,
            status='Approved'
        )
        db.session.add(doc)
        db.session.commit()
        doc_id = doc.id

    resp = client.get(f'/generation/{doc_id}/export/pdf')
    assert resp.status_code == 200
    assert resp.mimetype == 'application/pdf'
    assert 'attachment;' in resp.headers.get('Content-Disposition', '')
    # PDF Magic bytes check
    assert resp.data.startswith(b'%PDF-')
    assert len(resp.data) > 1000


def test_export_word_stream(client, staff_user, app):
    """Export Word route returns valid docx byte stream with proper headers."""
    client.post(
        '/auth/login',
        data={'username': 'staff_test', 'password': 'StaffPass123!'},
        follow_redirects=True,
    )

    with app.app_context():
        user = User.query.filter_by(username='staff_test').first()
        doc = GeneratedDocument(
            title='Official Memo DOCX Test',
            template_type='admin_request',
            content_json=json.dumps({
                'title': 'Official Memo DOCX Test',
                'request_type': 'Budget',
                'date': 'October 17, 2026',
                'requester_name': 'Staff Member',
                'requester_dept': 'Computer Engineering - Al-Nahrain University',
                'details': 'Budget request for server hardware.'
            }),
            creator_id=user.id,
            status='Approved'
        )
        db.session.add(doc)
        db.session.commit()
        doc_id = doc.id

    resp = client.get(f'/generation/{doc_id}/export/word')
    assert resp.status_code == 200
    assert resp.mimetype == 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
    assert 'attachment;' in resp.headers.get('Content-Disposition', '')
    # DOCX is a zip file, starts with 'PK\x03\x04'
    assert resp.data.startswith(b'PK\x03\x04')
    assert len(resp.data) > 1000


def test_generation_list_and_filters(client, staff_user, app):
    """List route displays documents and responds to filter queries."""
    client.post(
        '/auth/login',
        data={'username': 'staff_test', 'password': 'StaffPass123!'},
        follow_redirects=True,
    )

    with app.app_context():
        user = User.query.filter_by(username='staff_test').first()
        doc1 = GeneratedDocument(
            title='Alpha Document',
            template_type='official_letter',
            content_json=json.dumps({'title': 'Alpha Document'}),
            creator_id=user.id,
            status='Draft'
        )
        doc2 = GeneratedDocument(
            title='Beta Document',
            template_type='admin_request',
            content_json=json.dumps({'title': 'Beta Document'}),
            creator_id=user.id,
            status='Approved'
        )
        db.session.add_all([doc1, doc2])
        db.session.commit()

    resp = client.get('/generation/list')
    assert resp.status_code == 200
    assert b'Alpha Document' in resp.data
    assert b'Beta Document' in resp.data

    # Filter by template
    resp_filter = client.get('/generation/list?template=official_letter')
    assert resp_filter.status_code == 200
    assert b'Alpha Document' in resp_filter.data
    assert b'Beta Document' not in resp_filter.data

    # Filter by status
    resp_status = client.get('/generation/list?status=Approved')
    assert resp_status.status_code == 200
    assert b'Beta Document' in resp_status.data
    assert b'Alpha Document' not in resp_status.data

    # Search filter
    resp_search = client.get('/generation/list?q=Alpha')
    assert resp_search.status_code == 200
    assert b'Alpha Document' in resp_search.data
    assert b'Beta Document' not in resp_search.data


def test_pdf_generator_service_direct():
    """Verify PDFGenerator service directly creates valid PDFs for all templates and reports."""
    pdf_gen = PDFGenerator()

    # 1. Official Letter
    letter_pdf = pdf_gen.generate_official_letter({
        'title': 'Test Letter',
        'reference_number': 'REF-12345',
        'date': 'October 17, 2026',
        'from_name': 'Prof. John',
        'from_title': 'Director',
        'from_dept': 'IT Services',
        'recipient_name': 'Dr. Sarah',
        'recipient_title': 'Dean',
        'recipient_dept': 'Faculty of Science',
        'subject': 'Service Upgrade Notice',
        'body': 'This is to officially inform you regarding system maintenance on Saturday.'
    })
    assert letter_pdf.startswith(b'%PDF-')
    assert len(letter_pdf) > 1000

    # 2. Administrative Request
    request_pdf = pdf_gen.generate_admin_request({
        'title': 'Test Request',
        'request_type': 'Equipment',
        'date': 'October 17, 2026',
        'requester_name': 'Jane Engineer',
        'requester_id': 'ENG-404',
        'requester_dept': 'Civil Eng',
        'supervisor_name': 'Dr. Supervisor',
        'details': 'Need 2 new digital multimeters for the student laboratory.'
    })
    assert request_pdf.startswith(b'%PDF-')
    assert len(request_pdf) > 1000

    # 3. Meeting Minutes
    minutes_pdf = pdf_gen.generate_meeting_minutes({
        'title': 'Minutes of Senate',
        'meeting_title': 'University Senate Meeting',
        'meeting_date': 'October 17, 2026',
        'location': 'Council Chamber',
        'attendees': '35 Senators present',
        'agenda_items': '1. Academic Regulations\n2. Research Grants',
        'decisions': '1. Adopted revised regulations.\n2. Approved 12 new grants.',
        'secretary_name': 'Registrar',
        'chairman_name': 'President'
    })
    assert minutes_pdf.startswith(b'%PDF-')
    assert len(minutes_pdf) > 1000

    # 4. Statistical Report
    stats_pdf = pdf_gen.generate_report({
        'title': 'Quarterly Administrative Report',
        'total_documents': 450,
        'approved_count': 320,
        'pending_count': 85,
        'review_count': 30,
        'rejected_count': 15,
        'departments': [
            {'name': 'Computer Science', 'count': 120},
            {'name': 'Administration', 'count': 180},
            {'name': 'Finance', 'count': 150},
        ],
        'categories': [
            {'name': 'Official Correspondence', 'count': 200},
            {'name': 'Administrative Requests', 'count': 150},
            {'name': 'Meeting Minutes', 'count': 100},
        ]
    })
    assert stats_pdf.startswith(b'%PDF-')
    assert len(stats_pdf) > 1000


def test_word_generator_service_direct():
    """Verify WordGenerator service directly creates valid docx files for all templates."""
    word_gen = WordGenerator()

    # 1. Official Letter
    letter_docx = word_gen.generate_official_letter({
        'title': 'Test Letter Docx',
        'reference_number': 'DOCX-101',
        'date': 'October 17, 2026',
        'from_name': 'Prof. John',
        'from_title': 'Director',
        'from_dept': 'IT Services',
        'recipient_name': 'Dr. Sarah',
        'recipient_title': 'Dean',
        'recipient_dept': 'Faculty of Science',
        'subject': 'DOCX Test Subject',
        'body': 'This is a test body paragraph in python-docx generator.'
    })
    assert letter_docx.startswith(b'PK\x03\x04')
    assert len(letter_docx) > 1000

    # 2. Administrative Request
    request_docx = word_gen.generate_admin_request({
        'title': 'Test Admin Request Docx',
        'request_type': 'Leave',
        'date': 'October 17, 2026',
        'requester_name': 'Alice Staff',
        'requester_id': 'STAFF-1',
        'requester_dept': 'Finance',
        'supervisor_name': 'Finance Director',
        'details': 'DOCX Administrative request details.'
    })
    assert request_docx.startswith(b'PK\x03\x04')
    assert len(request_docx) > 1000

    # 3. Meeting Minutes
    minutes_docx = word_gen.generate_meeting_minutes({
        'title': 'Minutes Docx',
        'meeting_title': 'Meeting Minutes Docx',
        'meeting_date': 'October 17, 2026',
        'location': 'Room 101',
        'attendees': 'A, B, C',
        'agenda_items': 'Agenda Item 1\nAgenda Item 2',
        'decisions': 'Decision 1\nDecision 2',
        'secretary_name': 'Sec',
        'chairman_name': 'Chair'
    })
    assert minutes_docx.startswith(b'PK\x03\x04')
    assert len(minutes_docx) > 1000

