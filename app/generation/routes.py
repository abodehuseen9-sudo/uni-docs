"""
Document Generation blueprint routes.
Provides:
- Template chooser & recent documents
- Step-by-step wizard with live A4 preview
- Document approval & state management
- ReportLab PDF export
- python-docx Word export
- Full document generation archives
"""
import json
from datetime import datetime
from flask import (
    render_template, redirect, url_for, flash, request,
    send_file, abort, Response
)
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
import io

from . import generation_bp
from .forms import OfficialLetterForm, AdminRequestForm, MeetingMinutesForm
from ..models import GeneratedDocument
from ..extensions import db
from ..services.pdf_generator import PDFGenerator
from ..services.word_generator import WordGenerator


TEMPLATES_CONFIG = {
    'official_letter': {
        'name': 'Official Letter',
        'name_ar': 'خطاب رسمي',
        'form_class': OfficialLetterForm,
        'badge': 'Standard Correspondence',
        'badge_class': 'badge-primary',
        'icon': 'bi-envelope-paper-fill',
        'color': 'brand',
        'desc': 'Formal university correspondence with reference number, official letterhead, and signature blocks.',
    },
    'admin_request': {
        'name': 'Administrative Request',
        'name_ar': 'طلب إداري',
        'form_class': AdminRequestForm,
        'badge': 'Workflow Routing',
        'badge_class': 'badge-warning',
        'icon': 'bi-file-earmark-person-fill',
        'color': 'warning',
        'desc': 'Standardized request for leave, budget allocations, equipment requisitions, or administrative approvals.',
    },
    'meeting_minutes': {
        'name': 'Meeting Minutes',
        'name_ar': 'محضر اجتماع',
        'form_class': MeetingMinutesForm,
        'badge': 'Archival Record',
        'badge_class': 'badge-success',
        'icon': 'bi-people-fill',
        'color': 'success',
        'desc': 'Official committee or council minutes with attendance, agenda items, resolutions, and dual sign-offs.',
    },
}


@generation_bp.route('/')
@login_required
def index():
    """Template selector home and recent generated documents."""
    recent = (
        GeneratedDocument.query
        .order_by(GeneratedDocument.created_at.desc())
        .limit(10)
        .all()
    )
    return render_template(
        'generation/index.html',
        templates=TEMPLATES_CONFIG,
        recent=recent
    )


@generation_bp.route('/new/<template_type>', methods=['GET', 'POST'])
@login_required
def wizard(template_type: str):
    """
    Document Generation Wizard with live A4 preview.
    Steps:
      1. Template Selected
      2. Compose Details (Form)
      3. Live A4 Preview & Approve
    """
    key = template_type.lower().replace('-', '_')
    if key not in TEMPLATES_CONFIG:
        flash(f'Unknown template type "{template_type}". Please select a valid template.', 'danger')
        return redirect(url_for('generation.index'))

    cfg = TEMPLATES_CONFIG[key]
    form = cfg['form_class']()

    # Pre-fill defaults on initial GET
    if request.method == 'GET':
        today_str = datetime.utcnow().strftime('%B %d, %Y')
        if hasattr(form, 'date') and not form.date.data:
            form.date.data = today_str
        if hasattr(form, 'meeting_date') and not form.meeting_date.data:
            form.meeting_date.data = today_str
        if hasattr(form, 'reference_number') and not form.reference_number.data:
            form.reference_number.data = f"UNI-ADM-{datetime.utcnow().strftime('%Y%m%d')}-01"
        if hasattr(form, 'from_name') and not form.from_name.data:
            form.from_name.data = current_user.full_name or current_user.username
        if hasattr(form, 'from_dept') and not form.from_dept.data and current_user.department:
            form.from_dept.data = current_user.department
        if hasattr(form, 'requester_name') and not form.requester_name.data:
            form.requester_name.data = current_user.full_name or current_user.username
        if hasattr(form, 'requester_dept') and not form.requester_dept.data and current_user.department:
            form.requester_dept.data = current_user.department

    if form.validate_on_submit():
        # Extract form field values into clean dictionary
        data = {}
        for fieldname, field in form._fields.items():
            if fieldname not in ('csrf_token', 'submit'):
                data[fieldname] = field.data

        # Determine title
        doc_title = data.get('title') or f"{cfg['name']} - {datetime.utcnow().strftime('%Y-%m-%d')}"
        action_intent = request.form.get('action_intent', 'save')
        doc_status = 'Approved' if action_intent == 'approve' else 'Draft'

        gen_doc = GeneratedDocument(
            title=doc_title,
            template_type=key,
            content_json=json.dumps(data),
            creator_id=current_user.id,
            status=doc_status,
        )
        db.session.add(gen_doc)
        db.session.commit()

        if doc_status == 'Approved':
            flash(f'Document "{gen_doc.title}" has been created and approved for export!', 'success')
        else:
            flash(f'Document "{gen_doc.title}" drafted successfully. You can now preview and export.', 'info')

        return redirect(url_for('generation.preview', doc_id=gen_doc.id))

    return render_template(
        'generation/wizard.html',
        form=form,
        template_key=key,
        template_cfg=cfg
    )


@generation_bp.route('/<int:doc_id>/preview')
@login_required
def preview(doc_id: int):
    """View read-only A4 preview with Export buttons."""
    gen_doc = GeneratedDocument.query.get_or_404(doc_id)
    content = json.loads(gen_doc.content_json or '{}')
    cfg = TEMPLATES_CONFIG.get(gen_doc.template_type, TEMPLATES_CONFIG['official_letter'])

    return render_template(
        'generation/preview.html',
        doc=gen_doc,
        content=content,
        template_cfg=cfg
    )


@generation_bp.route('/<int:doc_id>/approve', methods=['POST'])
@login_required
def approve(doc_id: int):
    """Approve/finalize a drafted generated document."""
    gen_doc = GeneratedDocument.query.get_or_404(doc_id)
    gen_doc.status = 'Approved'
    db.session.commit()
    flash(f'Document "{gen_doc.title}" has been approved and finalized.', 'success')
    return redirect(url_for('generation.preview', doc_id=gen_doc.id))


@generation_bp.route('/<int:doc_id>/export/pdf')
@login_required
def export_pdf(doc_id: int):
    """Stream generated PDF via ReportLab."""
    gen_doc = GeneratedDocument.query.get_or_404(doc_id)
    data = json.loads(gen_doc.content_json or '{}')
    data['id'] = gen_doc.id

    pdf_gen = PDFGenerator()
    pdf_bytes = pdf_gen.generate_pdf(gen_doc.template_type, data)

    safe_title = secure_filename(gen_doc.title.replace(' ', '_')) or f"document_{gen_doc.id}"
    filename = f"{safe_title}.pdf"

    return Response(
        pdf_bytes,
        mimetype='application/pdf',
        headers={
            'Content-Disposition': f'attachment; filename="{filename}"',
            'Content-Length': str(len(pdf_bytes)),
        }
    )


@generation_bp.route('/<int:doc_id>/export/word')
@login_required
def export_word(doc_id: int):
    """Stream generated Word (.docx) file via python-docx."""
    gen_doc = GeneratedDocument.query.get_or_404(doc_id)
    data = json.loads(gen_doc.content_json or '{}')
    data['id'] = gen_doc.id

    word_gen = WordGenerator()
    docx_bytes = word_gen.generate_docx(gen_doc.template_type, data)

    safe_title = secure_filename(gen_doc.title.replace(' ', '_')) or f"document_{gen_doc.id}"
    filename = f"{safe_title}.docx"

    return Response(
        docx_bytes,
        mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        headers={
            'Content-Disposition': f'attachment; filename="{filename}"',
            'Content-Length': str(len(docx_bytes)),
        }
    )


@generation_bp.route('/list')
@login_required
def list_documents():
    """List all generated documents with pagination and filters."""
    template_filter = request.args.get('template', 'all')
    status_filter = request.args.get('status', 'all')
    search_query = request.args.get('q', '').strip()

    query = GeneratedDocument.query
    if template_filter != 'all':
        query = query.filter_by(template_type=template_filter)
    if status_filter != 'all':
        query = query.filter_by(status=status_filter)
    if search_query:
        query = query.filter(GeneratedDocument.title.ilike(f'%{search_query}%'))

    page = request.args.get('page', 1, type=int)
    pagination = query.order_by(GeneratedDocument.created_at.desc()).paginate(page=page, per_page=15)

    return render_template(
        'generation/list.html',
        documents=pagination.items,
        pagination=pagination,
        templates=TEMPLATES_CONFIG,
        current_template=template_filter,
        current_status=status_filter,
        search_query=search_query
    )
