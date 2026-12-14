"""
tests/test_workflow.py
----------------------
Tests for Workflow blueprint: review queue, Kanban board, AJAX drag-and-drop transitions, and approve/reject.
"""
import pytest
from app.models import Document, WorkflowEntry, DocumentHistory
from app.extensions import db


def _create_test_document(app, user, title="Workflow Test Document", status="Pending"):
    with app.app_context():
        doc = Document(
            title=title,
            uploader_id=user.id,
            status=status,
            department=user.department,
            file_path="mock/path.pdf"
        )
        db.session.add(doc)
        db.session.flush()

        wf = WorkflowEntry(
            document_id=doc.id,
            assigned_user_id=user.id,
            status=status,
            notes="Initial workflow entry"
        )
        db.session.add(wf)
        db.session.commit()
        return doc.id, wf.id


def test_workflow_requires_login(client):
    res = client.get('/workflow/')
    assert res.status_code == 302
    assert '/auth/login' in res.location


def test_kanban_board_renders(client, app, admin_user):
    doc_id, _ = _create_test_document(app, admin_user, "Kanban Pending Doc", "Pending")
    with client.session_transaction() as sess:
        sess['_user_id'] = str(admin_user.id)

    res = client.get('/workflow/kanban')
    assert res.status_code == 200
    assert b"Document Workflow Tracking" in res.data
    assert b"Kanban Pending Doc" in res.data


def test_api_update_status_ajax(client, app, admin_user):
    doc_id, _ = _create_test_document(app, admin_user, "Transition Doc", "Pending")
    with client.session_transaction() as sess:
        sess['_user_id'] = str(admin_user.id)

    res = client.post('/workflow/api/update-status', json={
        'doc_id': doc_id,
        'new_status': 'Under Review',
        'notes': 'Moved to review via Kanban board'
    })
    assert res.status_code == 200
    data = res.get_json()
    assert data['success'] is True
    assert data['new_status'] == 'Under Review'

    with app.app_context():
        updated_doc = db.session.get(Document, doc_id)
        assert updated_doc.status == 'Under Review'
        # Check history was logged
        h = DocumentHistory.query.filter_by(document_id=doc_id).order_by(DocumentHistory.timestamp.desc()).first()
        assert h is not None
        assert 'Under Review' in h.details


def test_api_update_status_invalid(client, app, admin_user):
    with client.session_transaction() as sess:
        sess['_user_id'] = str(admin_user.id)

    res = client.post('/workflow/api/update-status', json={
        'doc_id': 9999,
        'new_status': 'InvalidStatus'
    })
    assert res.status_code == 400


def test_approve_workflow_entry(client, app, admin_user):
    doc_id, wf_id = _create_test_document(app, admin_user, "To Approve Doc", "Under Review")
    with client.session_transaction() as sess:
        sess['_user_id'] = str(admin_user.id)

    res = client.post(f'/workflow/{wf_id}/approve', data={'notes': 'Looks good to approve'})
    assert res.status_code == 302

    with app.app_context():
        doc = db.session.get(Document, doc_id)
        assert doc.status == 'Approved'


def test_reject_workflow_entry(client, app, admin_user):
    doc_id, wf_id = _create_test_document(app, admin_user, "To Reject Doc", "Under Review")
    with client.session_transaction() as sess:
        sess['_user_id'] = str(admin_user.id)

    res = client.post(f'/workflow/{wf_id}/reject', data={'notes': 'Missing budget authorization'})
    assert res.status_code == 302

    with app.app_context():
        doc = db.session.get(Document, doc_id)
        assert doc.status == 'Rejected'


def test_assign_document_to_user(client, app, admin_user, staff_user):
    """Assigning a document to an approved, active user redirects and records the assignment."""
    with app.app_context():
        doc = Document(
            title="Assign Me Doc",
            uploader_id=admin_user.id,
            status="Pending",
            department=admin_user.department,
            file_path="mock/path.pdf"
        )
        db.session.add(doc)
        db.session.commit()
        doc_id = doc.id

    with client.session_transaction() as sess:
        sess['_user_id'] = str(admin_user.id)

    res = client.post(f'/workflow/assign/{doc_id}', data={'assigned_user_id': staff_user.id})
    assert res.status_code == 302
    assert '/workflow/kanban' in res.location

    with app.app_context():
        doc = db.session.get(Document, doc_id)
        assert doc.status == 'Under Review'
        wf = WorkflowEntry.query.filter_by(document_id=doc_id).first()
        assert wf is not None
        assert wf.assigned_user_id == staff_user.id

