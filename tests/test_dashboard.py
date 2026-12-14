"""
tests/test_dashboard.py
-----------------------
Tests for Dashboard blueprint: KPI overview, report page, and ReportLab PDF executive export.
"""
import pytest
from app.models import Document, GeneratedDocument
from app.extensions import db


def test_dashboard_requires_login(client):
    res = client.get('/')
    assert res.status_code == 302
    assert '/auth/login' in res.location


def test_dashboard_renders(client, app, admin_user):
    with client.session_transaction() as sess:
        sess['_user_id'] = str(admin_user.id)

    res = client.get('/')
    assert res.status_code == 200
    assert b"Dashboard" in res.data


def test_dashboard_report_page(client, app, admin_user):
    with client.session_transaction() as sess:
        sess['_user_id'] = str(admin_user.id)

    res = client.get('/report')
    assert res.status_code == 200
    assert b"University Administrative Analytics" in res.data
    assert b"Export Executive PDF" in res.data


def test_dashboard_export_pdf(client, app, admin_user):
    with client.session_transaction() as sess:
        sess['_user_id'] = str(admin_user.id)

    res = client.get('/report/export/pdf')
    assert res.status_code == 200
    assert res.headers['Content-Type'] == 'application/pdf'
    assert b"%PDF-" in res.data[:10]

