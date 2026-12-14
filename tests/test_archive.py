"""
tests/test_archive.py
---------------------
Tests for Archive blueprint: browsing, search, multi-facet filtering, debounce API, and downloads.
"""
import os
import pytest
from datetime import date
from flask_login import login_user
from app.models import Document, Category, User
from app.extensions import db


def _create_approved_document(app, user, title, doc_num, cat_id=1, dept='Computer Engineering - Al-Nahrain University', keywords='ai, machine learning'):
    with app.app_context():
        doc = Document(
            title=title,
            document_number=doc_num,
            document_date=date(2026, 4, 15),
            category_id=cat_id,
            department=dept,
            file_path=os.path.join(app.config['UPLOAD_FOLDER'], f'{doc_num}.pdf'),
            uploader_id=user.id,
            status='Approved',
            extracted_text=f"Official content for {title} with number {doc_num}. Department: {dept}.",
            keywords=keywords,
            subject=f"Subject of {title}"
        )
        # Create a mock physical file
        os.makedirs(os.path.dirname(doc.file_path), exist_ok=True)
        with open(doc.file_path, 'w', encoding='utf-8') as f:
            f.write(f"%PDF-1.4 Mock document {doc_num}")
        db.session.add(doc)
        db.session.commit()
        doc_id = doc.id
    return doc_id


def test_archive_requires_login(client):
    res = client.get('/archive/')
    assert res.status_code == 302
    assert '/auth/login' in res.location


def test_archive_renders_approved_docs(client, app, admin_user):
    doc_id = _create_approved_document(app, admin_user, "Annual IT Review", "DOC-IT-001")
    with client.session_transaction() as sess:
        sess['_user_id'] = str(admin_user.id)
    res = client.get('/archive/')
    assert res.status_code == 200
    assert b"Institutional Document Archive" in res.data
    assert b"DOC-IT-001" in res.data


def test_archive_filter_by_query(client, app, admin_user):
    doc1 = _create_approved_document(app, admin_user, "Cybersecurity Guidelines", "CYB-2026-01", keywords="security, crypto")
    doc2 = _create_approved_document(app, admin_user, "Library Books Procurement", "LIB-2026-02", keywords="books, catalog")

    with client.session_transaction() as sess:
        sess['_user_id'] = str(admin_user.id)

    res = client.get('/archive/?q=Cybersecurity')
    assert res.status_code == 200
    assert b"CYB-2026-01" in res.data
    assert b"LIB-2026-02" not in res.data


def test_archive_filter_by_category(client, app, admin_user):
    doc1 = _create_approved_document(app, admin_user, "Official Letter", "LET-01", cat_id=1)
    doc2 = _create_approved_document(app, admin_user, "Financial Audit", "FIN-01", cat_id=6)

    with client.session_transaction() as sess:
        sess['_user_id'] = str(admin_user.id)

    res = client.get('/archive/?category_id=6')
    assert res.status_code == 200
    assert b"FIN-01" in res.data
    assert b"LET-01" not in res.data


def test_archive_api_debounce_search(client, app, admin_user):
    _create_approved_document(app, admin_user, "Quantum Computing Research", "DOC-QC-99", keywords="quantum, physics")
    with client.session_transaction() as sess:
        sess['_user_id'] = str(admin_user.id)

    res = client.get('/archive/api/search?q=Quantum')
    assert res.status_code == 200
    data = res.get_json()
    assert 'results' in data
    assert len(data['results']) >= 1
    assert data['results'][0]['document_number'] == 'DOC-QC-99'


def test_archive_download_authenticated(client, app, admin_user):
    doc_id = _create_approved_document(app, admin_user, "Downloadable Document", "DOC-DL-01")
    with client.session_transaction() as sess:
        sess['_user_id'] = str(admin_user.id)

    res = client.get(f'/archive/{doc_id}/download')
    assert res.status_code == 200
    assert b"%PDF-1.4 Mock document DOC-DL-01" in res.data

