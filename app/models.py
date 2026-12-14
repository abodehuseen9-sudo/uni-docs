"""
Database models for the University Document Management System.

Models:
    User            - System users with role-based access (admin / staff)
    Category        - Document categories (bilingual EN/AR)
    Document        - Uploaded and classified documents
    WorkflowEntry   - Per-document workflow state machine
    DocumentHistory - Immutable audit log of document actions
    GeneratedDocument - AI-generated documents from templates
"""
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from .extensions import db


# ---------------------------------------------------------------------------
# User model
# ---------------------------------------------------------------------------
class User(UserMixin, db.Model):
    """System user.  role is either 'admin' or 'staff'."""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='staff')  # 'admin' | 'staff'
    department = db.Column(db.String(100), nullable=True)
    status = db.Column(db.String(20), nullable=False, default='approved')  # 'pending' | 'approved' | 'rejected'
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    profile_image = db.Column(db.String(255), nullable=True)
    reset_token = db.Column(db.String(255), nullable=True)
    reset_token_expiry = db.Column(db.DateTime, nullable=True)

    # Relationships
    uploaded_documents = db.relationship(
        'Document', backref='uploader', lazy='dynamic', foreign_keys='Document.uploader_id'
    )
    workflow_assignments = db.relationship(
        'WorkflowEntry', backref='assigned_user', lazy='dynamic', foreign_keys='WorkflowEntry.assigned_user_id'
    )
    history_entries = db.relationship(
        'DocumentHistory', backref='actor', lazy='dynamic', foreign_keys='DocumentHistory.user_id'
    )
    generated_documents = db.relationship(
        'GeneratedDocument', backref='creator', lazy='dynamic', foreign_keys='GeneratedDocument.creator_id'
    )

    def set_password(self, password: str) -> None:
        """Hash and store the user's password."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        """Verify a plaintext password against the stored hash."""
        return check_password_hash(self.password_hash, password)

    def is_admin(self) -> bool:
        """Return True if this user has admin-level privileges (admin or super_admin)."""
        return self.role in ('admin', 'super_admin')

    def is_super_admin(self) -> bool:
        """Return True if this user holds the top-tier super_admin role."""
        return self.role == 'super_admin'

    def is_approved(self) -> bool:
        """Return True if this user's account has been approved by an admin."""
        return self.status == 'approved'

    def is_pending(self) -> bool:
        """Return True if this user's account is pending approval."""
        return self.status == 'pending'

    def is_rejected(self) -> bool:
        """Return True if this user's account has been rejected."""
        return self.status == 'rejected'

    def __repr__(self) -> str:
        return f'<User {self.username} ({self.role}, {self.status})>'


# ---------------------------------------------------------------------------
# Category model
# ---------------------------------------------------------------------------
class Category(db.Model):
    """Document category, stored in both English and Arabic."""
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    name_ar = db.Column(db.String(100), nullable=True)

    documents = db.relationship('Document', backref='category', lazy='dynamic')

    def __repr__(self) -> str:
        return f'<Category {self.name}>'


# ---------------------------------------------------------------------------
# Document model
# ---------------------------------------------------------------------------
class Document(db.Model):
    """
    Uploaded document record including extracted metadata and classification
    results produced by the ML pipeline.
    """
    __tablename__ = 'documents'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    document_number = db.Column(db.String(100), nullable=True)
    document_date = db.Column(db.Date, nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True, index=True)
    department = db.Column(db.String(100), nullable=True)
    file_path = db.Column(db.String(512), nullable=True)
    uploader_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    assigned_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    extracted_text = db.Column(db.Text, nullable=True)
    keywords = db.Column(db.String(512), nullable=True)
    status = db.Column(db.String(50), nullable=False, default='Pending')
    sender = db.Column(db.String(200), nullable=True)
    recipient = db.Column(db.String(200), nullable=True)
    subject = db.Column(db.String(255), nullable=True)
    confidence_score = db.Column(db.Float, nullable=True)

    # Relationships
    workflow_entries = db.relationship(
        'WorkflowEntry', backref='document', lazy='dynamic', cascade='all, delete-orphan'
    )
    history = db.relationship(
        'DocumentHistory', backref='document', lazy='dynamic', cascade='all, delete-orphan',
        order_by='DocumentHistory.timestamp'
    )
    assigned_user = db.relationship(
        'User', backref='assigned_documents', foreign_keys='Document.assigned_user_id'
    )

    def __repr__(self) -> str:
        return f'<Document {self.id}: {self.title}>'


# ---------------------------------------------------------------------------
# WorkflowEntry model
# ---------------------------------------------------------------------------
class WorkflowEntry(db.Model):
    """
    Single workflow step for a document.
    Status transitions: Pending → Under Review → Approved | Rejected
    """
    __tablename__ = 'workflow'

    id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.Integer, db.ForeignKey('documents.id'), nullable=False, index=True)
    assigned_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True, index=True)
    status = db.Column(db.String(50), nullable=False, default='Pending')  # Pending | Under Review | Approved | Rejected
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    notes = db.Column(db.Text, nullable=True)

    def __repr__(self) -> str:
        return f'<WorkflowEntry doc={self.document_id} status={self.status}>'


class AdminAuditLog(db.Model):
    """
    Immutable audit trail of administrative actions (approve, reject, role
    changes, deactivation, deletion, etc.).  Viewed by super_admins for
    oversight of what administrators are doing in the system.
    """
    __tablename__ = 'admin_audit_log'

    id = db.Column(db.Integer, primary_key=True)
    actor_id = db.Column(db.Integer, nullable=True, index=True)
    actor_username = db.Column(db.String(80), nullable=True)
    action = db.Column(db.String(100), nullable=False)
    target_username = db.Column(db.String(80), nullable=True)
    details = db.Column(db.Text, nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self) -> str:
        return f'<AdminAuditLog actor={self.actor_username} action={self.action}>'


# ---------------------------------------------------------------------------
# DocumentHistory model (audit log)
# ---------------------------------------------------------------------------
class DocumentHistory(db.Model):
    """Immutable audit log entry for every action taken on a document."""
    __tablename__ = 'document_history'

    id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.Integer, db.ForeignKey('documents.id'), nullable=False, index=True)
    action = db.Column(db.String(100), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True, index=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    details = db.Column(db.Text, nullable=True)

    def __repr__(self) -> str:
        return f'<DocumentHistory doc={self.document_id} action={self.action}>'


# ---------------------------------------------------------------------------
# GeneratedDocument model
# ---------------------------------------------------------------------------
class GeneratedDocument(db.Model):
    """
    Document produced by the AI generation wizard.
    content_json stores the raw form values used to render the document.
    """
    __tablename__ = 'generated_documents'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    template_type = db.Column(db.String(100), nullable=False)  # official_letter | admin_request | meeting_minutes
    content_json = db.Column(db.Text, nullable=True)           # JSON-serialized form data
    file_path = db.Column(db.String(512), nullable=True)       # Saved PDF path (optional)
    creator_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    status = db.Column(db.String(50), nullable=False, default='Draft')  # Draft | Finalized

    def __repr__(self) -> str:
        return f'<GeneratedDocument {self.id}: {self.title}>'
