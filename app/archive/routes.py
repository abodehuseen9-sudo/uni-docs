"""
Archive blueprint routes:
- Advanced search & multi-facet filtering (full-text, category, department, date range)
- Instant debounce live search API
- Secure archived document viewing and downloads
"""
from datetime import datetime
from flask import render_template, request, jsonify, send_file, abort, current_app
from flask_login import login_required, current_user
import os

from . import archive_bp
from ..models import Document, Category
from ..utils import check_document_access, can_access_document

DEPARTMENTS = [
    'Computer Engineering - Al-Nahrain University',
]


@archive_bp.route('/')
@login_required
def index():
    """Browse and filter archived (Approved) documents with pagination."""
    q = request.args.get('q', '').strip()
    category_id = request.args.get('category_id', type=int)
    department = request.args.get('department', '').strip()
    date_from = request.args.get('date_from', '').strip()
    date_to = request.args.get('date_to', '').strip()
    page = request.args.get('page', 1, type=int)

    query = Document.query.filter_by(status='Approved')

    # RBAC: staff can see their department or general docs
    if not current_user.is_admin():
        user_dept = current_user.department
        if user_dept:
            query = query.filter(
                (Document.department == user_dept) |
                (Document.uploader_id == current_user.id) |
                (Document.department.is_(None)) |
                (Document.department == 'Computer Engineering - Al-Nahrain University')
            )
        else:
            query = query.filter_by(uploader_id=current_user.id)

    # Multi-field search
    if q:
        like = f'%{q}%'
        query = query.filter(
            (Document.title.ilike(like)) |
            (Document.document_number.ilike(like)) |
            (Document.subject.ilike(like)) |
            (Document.sender.ilike(like)) |
            (Document.recipient.ilike(like)) |
            (Document.keywords.ilike(like)) |
            (Document.extracted_text.ilike(like))
        )

    if category_id:
        query = query.filter_by(category_id=category_id)

    if department:
        query = query.filter_by(department=department)

    if date_from:
        try:
            d_from = datetime.strptime(date_from, '%Y-%m-%d').date()
            query = query.filter(Document.document_date >= d_from)
        except ValueError:
            pass

    if date_to:
        try:
            d_to = datetime.strptime(date_to, '%Y-%m-%d').date()
            query = query.filter(Document.document_date <= d_to)
        except ValueError:
            pass

    pagination = query.order_by(Document.created_at.desc()).paginate(page=page, per_page=15)
    categories = Category.query.order_by(Category.name).all()

    return render_template(
        'archive/index.html',
        documents=pagination.items,
        pagination=pagination,
        categories=categories,
        departments=DEPARTMENTS,
        q=q,
        selected_category=category_id,
        selected_department=department,
        date_from=date_from,
        date_to=date_to,
    )


@archive_bp.route('/api/search')
@login_required
def api_search():
    """Live JSON endpoint for debounce search."""
    q = request.args.get('q', '').strip()
    category_id = request.args.get('category_id', type=int)

    query = Document.query.filter_by(status='Approved')

    if not current_user.is_admin():
        user_dept = current_user.department
        if user_dept:
            query = query.filter(
                (Document.department == user_dept) |
                (Document.uploader_id == current_user.id) |
                (Document.department.is_(None)) |
                (Document.department == 'Computer Engineering - Al-Nahrain University')
            )
        else:
            query = query.filter_by(uploader_id=current_user.id)

    if q:
        like = f'%{q}%'
        query = query.filter(
            (Document.title.ilike(like)) |
            (Document.document_number.ilike(like)) |
            (Document.subject.ilike(like)) |
            (Document.keywords.ilike(like))
        )

    if category_id:
        query = query.filter_by(category_id=category_id)

    docs = query.order_by(Document.created_at.desc()).limit(10).all()

    results = []
    for d in docs:
        results.append({
            'id': d.id,
            'title': d.title,
            'document_number': d.document_number or f'DOC-{d.id}',
            'category': d.category.name if d.category else 'General',
            'department': d.department or 'General',
            'date': d.document_date.strftime('%Y-%m-%d') if d.document_date else (d.created_at.strftime('%Y-%m-%d') if d.created_at else ''),
            'view_url': f'/documents/{d.id}',
        })

    return jsonify({'results': results, 'count': len(results)})


@archive_bp.route('/<int:doc_id>/download')
@login_required
def download(doc_id: int):
    """Securely download an archived document."""
    doc = Document.query.get_or_404(doc_id)
    check_document_access(doc)

    if not doc.file_path or not os.path.exists(doc.file_path):
        abort(404, description="Archived file not found on disk.")

    download_name = f"{doc.document_number or 'DOC'}_{os.path.basename(doc.file_path)}"
    return send_file(doc.file_path, as_attachment=True, download_name=download_name)
