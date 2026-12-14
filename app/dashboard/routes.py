"""
Dashboard routes: KPI overview, recent documents, workflow summary.
"""
import io
from datetime import datetime
from flask import render_template, send_file
from flask_login import login_required, current_user
from . import dashboard_bp
from ..models import Document, WorkflowEntry, GeneratedDocument, User
from ..extensions import db
from ..services.pdf_generator import PDFGenerator


@dashboard_bp.route('/')
@login_required
def index():
    """Main dashboard with KPI cards and recent activity."""
    # KPI counts
    total_docs = Document.query.count()
    pending_count = Document.query.filter_by(status='Pending').count()
    approved_count = Document.query.filter_by(status='Approved').count()
    rejected_count = Document.query.filter_by(status='Rejected').count()
    generated_count = GeneratedDocument.query.count()

    # Recent 5 documents
    recent_docs = (
        Document.query
        .order_by(Document.created_at.desc())
        .limit(5)
        .all()
    )

    # Pending workflow items for current user (staff) or all (admin)
    if current_user.is_admin():
        pending_workflows = (
            WorkflowEntry.query
            .filter_by(status='Pending')
            .order_by(WorkflowEntry.updated_at.desc())
            .limit(5)
            .all()
        )
    else:
        pending_workflows = (
            WorkflowEntry.query
            .filter_by(assigned_user_id=current_user.id, status='Pending')
            .order_by(WorkflowEntry.updated_at.desc())
            .limit(5)
            .all()
        )

    # Recent generated documents
    recent_generated = (
        GeneratedDocument.query
        .order_by(GeneratedDocument.created_at.desc())
        .limit(5)
        .all()
    )

    stats = {
        'total_docs': total_docs,
        'pending': pending_count,
        'approved': approved_count,
        'rejected': rejected_count,
        'generated': generated_count,
    }

    return render_template(
        'dashboard/index.html',
        stats=stats,
        recent_docs=recent_docs,
        pending_workflows=pending_workflows,
        recent_generated=recent_generated,
    )


@dashboard_bp.route('/report')
@login_required
def report():
    """Statistical summary and reporting view."""
    stats = {
        'total_docs': Document.query.count(),
        'pending': Document.query.filter_by(status='Pending').count(),
        'approved': Document.query.filter_by(status='Approved').count(),
        'rejected': Document.query.filter_by(status='Rejected').count(),
        'generated': GeneratedDocument.query.count(),
    }
    return render_template('dashboard/report.html', stats=stats)


@dashboard_bp.route('/report/export/pdf')
@login_required
def export_pdf():
    """Download executive analytics report as a PDF using ReportLab."""
    stats = {
        'total_docs': Document.query.count(),
        'pending': Document.query.filter_by(status='Pending').count(),
        'under_review': Document.query.filter_by(status='Under Review').count(),
        'approved': Document.query.filter_by(status='Approved').count(),
        'rejected': Document.query.filter_by(status='Rejected').count(),
        'generated': GeneratedDocument.query.count(),
    }
    generator = PDFGenerator()
    pdf_bytes = generator.generate_report(stats)
    buf = io.BytesIO(pdf_bytes)
    buf.seek(0)
    filename = f"university_analytics_report_{datetime.now().strftime('%Y%m%d')}.pdf"
    return send_file(
        buf,
        mimetype='application/pdf',
        as_attachment=True,
        download_name=filename
    )

