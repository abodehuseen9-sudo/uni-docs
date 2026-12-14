"""
Workflow blueprint routes: review queue, approve/reject actions.
"""
from flask import render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from . import workflow_bp
from ..models import Document, WorkflowEntry, DocumentHistory, User
from ..extensions import db
from ..utils import admin_required


@workflow_bp.route('/')
@login_required
def index():
    """Workflow review queue."""
    page = request.args.get('page', 1, type=int)

    if current_user.is_admin():
        entries = (
            WorkflowEntry.query
            .order_by(WorkflowEntry.updated_at.desc())
            .paginate(page=page, per_page=20)
        )
    else:
        entries = (
            WorkflowEntry.query
            .filter_by(assigned_user_id=current_user.id)
            .order_by(WorkflowEntry.updated_at.desc())
            .paginate(page=page, per_page=20)
        )

    return render_template('workflow/index.html', entries=entries)


@workflow_bp.route('/kanban')
@login_required
def kanban():
    """Kanban-style board showing Pending, Under Review, Approved, and Rejected documents."""
    columns = {
        'Pending': Document.query.filter_by(status='Pending').order_by(Document.created_at.desc()).all(),
        'Under Review': Document.query.filter_by(status='Under Review').order_by(Document.created_at.desc()).all(),
        'Approved': Document.query.filter_by(status='Approved').order_by(Document.created_at.desc()).all(),
        'Rejected': Document.query.filter_by(status='Rejected').order_by(Document.created_at.desc()).all(),
    }
    assignable_users = User.query.filter_by(status='approved', is_active=True).all()
    return render_template('workflow/kanban.html', columns=columns, assignable_users=assignable_users)


@workflow_bp.route('/api/update-status', methods=['POST'])
@login_required
def api_update_status():
    """AJAX endpoint for drag-and-drop Kanban updates."""
    data = request.get_json() or {}
    doc_id = data.get('doc_id')
    new_status = data.get('new_status')
    notes = data.get('notes', '')

    valid_statuses = ('Pending', 'Under Review', 'Approved', 'Rejected')
    if not doc_id or new_status not in valid_statuses:
        return jsonify({'success': False, 'error': 'Invalid document ID or status'}), 400

    doc = Document.query.get_or_404(doc_id)

    # Permission check: staff can only update documents for their department or if admin
    if not current_user.is_admin() and doc.department and doc.department != current_user.department:
        return jsonify({'success': False, 'error': 'Permission denied'}), 403

    old_status = doc.status
    doc.status = new_status

    wf = WorkflowEntry.query.filter_by(document_id=doc.id).order_by(WorkflowEntry.updated_at.desc()).first()
    if wf:
        wf.status = new_status
        if notes:
            wf.notes = notes
    else:
        wf = WorkflowEntry(
            document_id=doc.id,
            assigned_user_id=current_user.id,
            status=new_status,
            notes=notes or f"Status set to {new_status} via Kanban"
        )
        db.session.add(wf)

    history = DocumentHistory(
        document_id=doc.id,
        action=f"status_changed_{new_status.lower().replace(' ', '_')}",
        user_id=current_user.id,
        details=f"Status transitioned from '{old_status}' to '{new_status}' via Kanban."
    )
    db.session.add(history)
    db.session.commit()

    return jsonify({
        'success': True,
        'doc_id': doc.id,
        'old_status': old_status,
        'new_status': new_status,
        'message': f"Document #{doc.id} updated to {new_status}"
    })



@workflow_bp.route('/<int:entry_id>/approve', methods=['POST'])
@login_required
def approve(entry_id: int):
    """Approve a workflow entry and update the linked document status."""
    entry = WorkflowEntry.query.get_or_404(entry_id)
    notes = request.form.get('notes', '')

    entry.status = 'Approved'
    entry.notes = notes
    entry.document.status = 'Approved'

    history = DocumentHistory(
        document_id=entry.document_id,
        action='approved',
        user_id=current_user.id,
        details=notes or 'Approved via workflow.',
    )
    db.session.add(history)
    db.session.commit()
    flash('Document approved successfully.', 'success')
    return redirect(url_for('workflow.index'))


@workflow_bp.route('/<int:entry_id>/reject', methods=['POST'])
@login_required
def reject(entry_id: int):
    """Reject a workflow entry and update the linked document status."""
    entry = WorkflowEntry.query.get_or_404(entry_id)
    notes = request.form.get('notes', '')

    entry.status = 'Rejected'
    entry.notes = notes
    entry.document.status = 'Rejected'

    history = DocumentHistory(
        document_id=entry.document_id,
        action='rejected',
        user_id=current_user.id,
        details=notes or 'Rejected via workflow.',
    )
    db.session.add(history)
    db.session.commit()
    flash('Document rejected.', 'warning')
    return redirect(url_for('workflow.index'))


@workflow_bp.route('/assign/<int:doc_id>', methods=['POST'])
@login_required
@admin_required
def assign(doc_id: int):
    """Create a workflow entry assigning a document for review."""
    doc = Document.query.get_or_404(doc_id)
    assigned_user_id = request.form.get('assigned_user_id', type=int)
    user = db.session.get(User, assigned_user_id) if assigned_user_id else None

    if user is None:
        flash('Please select a valid user to assign this document.', 'danger')
        return redirect(url_for('workflow.kanban'))

    entry = WorkflowEntry(
        document_id=doc.id,
        assigned_user_id=user.id,
        status='Pending',
    )
    doc.status = 'Under Review'
    db.session.add(entry)

    history = DocumentHistory(
        document_id=doc.id,
        action='assigned_for_review',
        user_id=current_user.id,
        details=f'Assigned to user ID {user.id}',
    )
    db.session.add(history)
    db.session.commit()
    flash('Document assigned for review.', 'success')
    return redirect(url_for('workflow.kanban'))
