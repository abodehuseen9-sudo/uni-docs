"""
Documents blueprint routes:
- Upload with automatic PyMuPDF / Tesseract OCR extraction
- Split-screen verification & metadata review before workflow entry
- Document view, history audit trail, secure download, and deletion
"""
import io
import os
import uuid
from datetime import datetime

import fitz  # PyMuPDF
from flask import (
    render_template, redirect, url_for, flash, request,
    current_app, abort, send_file
)
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename

from . import documents_bp
from .forms import DocumentUploadForm, DocumentVerifyForm, DocumentSearchForm
from ..models import Document, DocumentHistory, Category, WorkflowEntry, User
from ..extensions import db
from ..utils import admin_required, check_document_access, can_access_document
from ..services.text_extraction import TextExtractor
from ..services.metadata_extractor import MetadataExtractor
from ..services.classifier import DocumentClassifier


def _allowed_file(filename: str) -> bool:
    ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
    return ext in current_app.config['ALLOWED_EXTENSIONS']


@documents_bp.route('/')
@login_required
def index():
    """List documents accessible to current user with search & filters."""
    form = DocumentSearchForm(request.args, meta={'csrf': False})
    form.category_id.choices = [(0, 'All Categories (جميع الفئات)')] + [
        (c.id, f"{c.name} ({c.name_ar or ''})") for c in Category.query.order_by(Category.name).all()
    ]

    query = Document.query

    # RBAC: Staff can only see their own department documents or documents they uploaded
    if not current_user.is_admin():
        user_dept = current_user.department
        if user_dept:
            query = query.filter(
                (Document.department == user_dept) |
                (Document.uploader_id == current_user.id) |
                (Document.department.is_(None))
            )
        else:
            query = query.filter_by(uploader_id=current_user.id)

    # Search query
    if form.q.data:
        q_term = f"%{form.q.data.strip()}%"
        query = query.filter(
            (Document.title.ilike(q_term)) |
            (Document.document_number.ilike(q_term)) |
            (Document.subject.ilike(q_term)) |
            (Document.sender.ilike(q_term)) |
            (Document.recipient.ilike(q_term)) |
            (Document.keywords.ilike(q_term))
        )

    # Status filter
    if form.status.data and form.status.data != 'all':
        query = query.filter_by(status=form.status.data)

    # Category filter
    if form.category_id.data and form.category_id.data > 0:
        query = query.filter_by(category_id=form.category_id.data)

    # Department filter
    if form.department.data and form.department.data != 'all':
        query = query.filter_by(department=form.department.data)

    page = request.args.get('page', 1, type=int)
    pagination = query.order_by(Document.created_at.desc()).paginate(page=page, per_page=15)

    return render_template(
        'documents/index.html',
        documents=pagination.items,
        pagination=pagination,
        form=form,
    )


@documents_bp.route('/inbox')
@login_required
def inbox():
    """Documents assigned to the current user."""
    documents = (
        Document.query
        .filter_by(assigned_user_id=current_user.id)
        .order_by(Document.created_at.desc())
        .all()
    )
    return render_template('documents/inbox.html', documents=documents)


@documents_bp.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    """
    Upload a document. Immediately extracts text via PyMuPDF or Tesseract OCR,
    then redirects to the split-screen verification view.
    """
    form = DocumentUploadForm()
    form.category_id.choices = [(0, '— Auto-detect via AI / None —')] + [
        (c.id, f"{c.name} ({c.name_ar or ''})") for c in Category.query.order_by(Category.name).all()
    ]

    if form.validate_on_submit():
        file = form.file.data
        if not file or not _allowed_file(file.filename):
            flash('Invalid file format. Allowed types: PDF, DOCX, DOC, JPG, PNG.', 'danger')
            return render_template('documents/upload.html', form=form)

        # Secure filename while preserving extension for Arabic/UTF-8 filenames
        raw_name = file.filename or 'document.pdf'
        ext = raw_name.rsplit('.', 1)[-1].lower() if '.' in raw_name else 'pdf'
        clean_base = secure_filename(raw_name.rsplit('.', 1)[0]) if '.' in raw_name else 'doc'
        if not clean_base:
            clean_base = 'doc'

        unique_prefix = uuid.uuid4().hex[:8]
        stored_filename = f"{unique_prefix}_{clean_base}.{ext}"
        orig_name = raw_name

        upload_folder = current_app.config['UPLOAD_FOLDER']
        os.makedirs(upload_folder, exist_ok=True)
        upload_path = os.path.join(upload_folder, stored_filename)
        file.save(upload_path)

        # Run text extraction
        extractor = TextExtractor()
        extract_result = extractor.extract(upload_path)

        extracted_text = extract_result.get('text', '')
        extract_method = extract_result.get('method', 'none')
        page_count = extract_result.get('page_count', 1)
        extract_error = extract_result.get('error')

        # Automated AI Classification & Metadata Extraction
        meta = {}
        clf_res = {}
        if extracted_text and len(extracted_text.strip()) >= 10:
            try:
                meta = MetadataExtractor().extract(extracted_text)
            except Exception as e:
                current_app.logger.warning(f"Metadata extraction error: {e}")

            try:
                clf = DocumentClassifier.get_instance()
                clf_res = clf.predict(extracted_text)
            except Exception as e:
                current_app.logger.warning(f"Classification error: {e}")

        # Determine document attributes
        doc_title = form.title.data.strip() if form.title.data else (meta.get('subject') or orig_name.rsplit('.', 1)[0].replace('_', ' ').replace('-', ' ').title())
        doc_num = meta.get('document_number')

        doc_date = None
        if meta.get('date'):
            try:
                doc_date = datetime.strptime(meta['date'], '%Y-%m-%d').date()
            except ValueError:
                pass

        detected_dept = meta.get('department')
        department = form.department.data or current_user.department or 'Computer Engineering - Al-Nahrain University'

        category_id = form.category_id.data if (form.category_id.data and form.category_id.data > 0) else clf_res.get('category_id')
        confidence = clf_res.get('confidence', 0.0)

        doc = Document(
            title=doc_title,
            document_number=doc_num,
            document_date=doc_date,
            department=department,
            category_id=category_id,
            file_path=upload_path,
            uploader_id=current_user.id,
            status='Pending',
            extracted_text=extracted_text,
            sender=meta.get('sender'),
            recipient=meta.get('recipient'),
            subject=meta.get('subject'),
            keywords=meta.get('keywords'),
            confidence_score=confidence,
        )
        db.session.add(doc)
        db.session.flush()

        # Audit History
        method_label = "PyMuPDF Text Layer" if extract_method == 'pymupdf' else ("Tesseract OCR (Fallback)" if extract_method == 'tesseract_ocr' else extract_method)
        cat_label = clf_res.get('category_name', 'General')
        conf_pct = int(confidence * 100) if confidence else 0
        history_details = (
            f"File: {orig_name} ({page_count} pages). Extracted via {method_label} ({len(extracted_text)} chars). "
            f"AI Category: {cat_label} ({conf_pct}% confidence)."
        )
        history = DocumentHistory(
            document_id=doc.id,
            action='uploaded',
            user_id=current_user.id,
            details=history_details
        )
        db.session.add(history)

        # Initial workflow entry
        workflow = WorkflowEntry(
            document_id=doc.id,
            assigned_user_id=None,
            status='Pending',
            notes=f'Document uploaded and queued for verification. Classified as {cat_label}.'
        )
        db.session.add(workflow)
        db.session.commit()

        if extract_error:
            flash(f'Document uploaded, but text extraction noted: {extract_error}', 'warning')
        else:
            flash(
                f'Document uploaded successfully! Extracted {len(extracted_text)} characters via {method_label}. '
                f'AI Classified as "{cat_label}" ({conf_pct}% confidence). Please verify metadata.',
                'success'
            )

        # Redirect to verification / edit screen
        return redirect(url_for('documents.verify', doc_id=doc.id))

    return render_template('documents/upload.html', form=form)


@documents_bp.route('/<int:doc_id>/verify', methods=['GET', 'POST'])
@login_required
def verify(doc_id: int):
    """
    Split-screen verification view:
    Shows extracted text / document info on one side, editable metadata form on the other.
    """
    doc = Document.query.get_or_404(doc_id)
    check_document_access(doc)

    form = DocumentVerifyForm()
    form.category_id.choices = [(0, '— Select Category —')] + [
        (c.id, f"{c.name} ({c.name_ar or ''})") for c in Category.query.order_by(Category.name).all()
    ]

    # Pre-populate form on GET
    if request.method == 'GET':
        form.title.data = doc.title
        form.document_number.data = doc.document_number
        form.document_date.data = doc.document_date.strftime('%Y-%m-%d') if doc.document_date else ''
        form.category_id.data = doc.category_id or 0
        form.department.data = doc.department or ''
        form.sender.data = doc.sender or ''
        form.recipient.data = doc.recipient or ''
        form.subject.data = doc.subject or ''
        form.keywords.data = doc.keywords or ''
        form.extracted_text.data = doc.extracted_text or ''

    if form.validate_on_submit():
        doc.title = form.title.data.strip()
        doc.document_number = form.document_number.data.strip() if form.document_number.data else None

        if form.document_date.data:
            try:
                doc.document_date = datetime.strptime(form.document_date.data.strip(), '%Y-%m-%d').date()
            except ValueError:
                pass

        doc.category_id = form.category_id.data if form.category_id.data and form.category_id.data > 0 else None
        doc.department = form.department.data if form.department.data else None
        doc.sender = form.sender.data.strip() if form.sender.data else None
        doc.recipient = form.recipient.data.strip() if form.recipient.data else None
        doc.subject = form.subject.data.strip() if form.subject.data else None
        doc.keywords = form.keywords.data.strip() if form.keywords.data else None
        doc.extracted_text = form.extracted_text.data

        # Log verification action in history
        history = DocumentHistory(
            document_id=doc.id,
            action='verified',
            user_id=current_user.id,
            details='Metadata and extracted text verified by user.'
        )
        db.session.add(history)
        db.session.commit()

        flash(f'Document "{doc.title}" verified and saved successfully!', 'success')
        return redirect(url_for('documents.view', doc_id=doc.id))

    # Detect extraction info from history
    last_upload_history = (
        doc.history.filter_by(action='uploaded')
        .order_by(DocumentHistory.timestamp.desc())
        .first()
    )
    extract_method_label = "PyMuPDF / OCR"
    if last_upload_history and last_upload_history.details:
        if 'Tesseract OCR' in last_upload_history.details:
            extract_method_label = "Tesseract OCR (Scanned Fallback)"
        elif 'PyMuPDF' in last_upload_history.details:
            extract_method_label = "PyMuPDF Native Text Layer"
        elif 'python-docx' in last_upload_history.details:
            extract_method_label = "python-docx"

    ext = doc.file_path.rsplit('.', 1)[-1].lower() if doc.file_path else ''
    preview_available = (
        bool(doc.file_path)
        and os.path.exists(doc.file_path)
        and ext in ('jpg', 'jpeg', 'png', 'pdf', 'tiff')
    )
    preview_url = url_for('documents.preview', doc_id=doc.id) if preview_available else None

    return render_template(
        'documents/verify.html',
        doc=doc,
        form=form,
        extract_method_label=extract_method_label,
        preview_available=preview_available,
        preview_url=preview_url,
    )


@documents_bp.route('/<int:doc_id>')
@login_required
def view(doc_id: int):
    """View full document details, extracted text, and audit history."""
    doc = Document.query.get_or_404(doc_id)
    check_document_access(doc)
    history = doc.history.order_by(DocumentHistory.timestamp.desc()).all()
    dept = doc.department or 'Computer Engineering - Al-Nahrain University'
    assignable_users = User.query.filter(
        User.department == dept,
        User.status == 'approved',
        User.is_active.is_(True),
        User.id != current_user.id,
    ).order_by(User.full_name, User.username).all()
    return render_template(
        'documents/view.html',
        doc=doc,
        history=history,
        assignable_users=assignable_users,
    )


@documents_bp.route('/<int:doc_id>/assign', methods=['POST'])
@login_required
@admin_required
def assign(doc_id: int):
    """Assign a document to a user in the same department."""
    doc = Document.query.get_or_404(doc_id)
    assigned_user_id = request.form.get('assigned_user_id', type=int)
    user = db.session.get(User, assigned_user_id) if assigned_user_id else None

    if user is None:
        flash('Please select a valid user to assign this document.', 'danger')
        return redirect(url_for('documents.view', doc_id=doc.id))

    doc.assigned_user_id = user.id

    history = DocumentHistory(
        document_id=doc.id,
        action='assigned',
        user_id=current_user.id,
        details=f'Document assigned from {current_user.full_name or current_user.username} to {user.full_name or user.username}.',
    )
    db.session.add(history)
    db.session.commit()

    flash(f'Document assigned to {user.full_name or user.username}.', 'success')
    return redirect(url_for('documents.view', doc_id=doc.id))


@documents_bp.route('/<int:doc_id>/download')
@login_required
def download(doc_id: int):
    """Download the original uploaded document file."""
    doc = Document.query.get_or_404(doc_id)
    check_document_access(doc)

    if not doc.file_path or not os.path.exists(doc.file_path):
        flash('The requested document file could not be found on the server storage.', 'danger')
        return redirect(url_for('documents.view', doc_id=doc.id))

    download_name = secure_filename(f"{doc.title}.{doc.file_path.rsplit('.', 1)[-1]}")
    return send_file(doc.file_path, as_attachment=True, download_name=download_name)


@documents_bp.route('/<int:doc_id>/preview')
@login_required
def preview(doc_id: int):
    """Serve an inline image preview of the first page of the uploaded document."""
    doc = Document.query.get_or_404(doc_id)
    check_document_access(doc)

    if not doc.file_path or not os.path.exists(doc.file_path):
        abort(404)

    ext = doc.file_path.rsplit('.', 1)[-1].lower()

    if ext in ('jpg', 'jpeg', 'png'):
        mimetype = 'image/png' if ext == 'png' else 'image/jpeg'
        return send_file(doc.file_path, mimetype=mimetype)

    if ext in ('pdf', 'tiff'):
        try:
            pdf_doc = fitz.open(doc.file_path)
            try:
                page = pdf_doc.load_page(0)
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
                img_bytes = pix.tobytes('png')
            finally:
                pdf_doc.close()
            return send_file(io.BytesIO(img_bytes), mimetype='image/png')
        except Exception:
            current_app.logger.exception('Failed to render document preview')
            abort(404)

    abort(404)


@documents_bp.route('/<int:doc_id>/re-extract', methods=['POST'])
@login_required
def re_extract(doc_id: int):
    """Re-run text extraction on the uploaded file (can force OCR)."""
    doc = Document.query.get_or_404(doc_id)
    check_document_access(doc)

    if not doc.file_path or not os.path.exists(doc.file_path):
        flash('Cannot re-extract: original file missing from server.', 'danger')
        return redirect(url_for('documents.view', doc_id=doc.id))

    extractor = TextExtractor()
    force_ocr = request.args.get('force_ocr') == '1'

    if force_ocr and doc.file_path.lower().endswith('.pdf'):
        doc_fitz = fitz.open(doc.file_path)
        res = extractor._ocr_pdf(doc_fitz, len(doc_fitz))
        doc_fitz.close()
    else:
        res = extractor.extract(doc.file_path)

    new_text = res.get('text', '')
    doc.extracted_text = new_text

    history = DocumentHistory(
        document_id=doc.id,
        action='re-extracted',
        user_id=current_user.id,
        details=f"Re-extracted via {res.get('method')} ({len(new_text)} chars)."
    )
    db.session.add(history)
    db.session.commit()

    flash(f"Re-extraction completed! Extracted {len(new_text)} characters via {res.get('method')}.", 'success')
    return redirect(url_for('documents.verify', doc_id=doc.id))


@documents_bp.route('/<int:doc_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete(doc_id: int):
    """Delete a document and clean up file on disk (admin only)."""
    doc = Document.query.get_or_404(doc_id)
    title = doc.title

    if doc.file_path and os.path.exists(doc.file_path):
        try:
            os.remove(doc.file_path)
        except OSError:
            pass

    db.session.delete(doc)
    db.session.commit()
    flash(f'Document "{title}" permanently deleted.', 'success')
    return redirect(url_for('documents.index'))
