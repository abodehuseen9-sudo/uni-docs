"""
WTForms forms for the Documents blueprint:
- DocumentUploadForm: Initial file intake
- DocumentVerifyForm: Split-screen metadata verification & text editing
- DocumentSearchForm: Archive search and filtering
"""
from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, SelectField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Optional, Length

DEPARTMENTS = [
    ('', '— Select Department —'),
    ('Computer Engineering - Al-Nahrain University', 'Computer Engineering - Al-Nahrain University'),
]


class DocumentUploadForm(FlaskForm):
    """Initial file upload form with drag-and-drop zone."""
    file = FileField('Document File', validators=[
        DataRequired(message='Please choose a document to upload.'),
        FileAllowed(['pdf', 'docx', 'doc', 'jpg', 'jpeg', 'png'], 'Allowed formats: PDF, DOCX, DOC, JPG, PNG.'),
    ])
    title = StringField('Document Title (Optional)', validators=[Optional(), Length(max=255)])
    department = SelectField('Department (Optional)', choices=DEPARTMENTS, validators=[Optional()])
    category_id = SelectField('Category (Optional)', coerce=int, validators=[Optional()])
    submit = SubmitField('Upload & Extract Text')


class DocumentVerifyForm(FlaskForm):
    """Verification form for review/editing of extracted metadata and text."""
    title = StringField('Document Title', validators=[DataRequired(), Length(max=255)])
    document_number = StringField('Document Number', validators=[Optional(), Length(max=100)])
    document_date = StringField('Document Date', validators=[Optional(), Length(max=50)])
    category_id = SelectField('Category', coerce=int, validators=[Optional()])
    department = SelectField('Department', choices=DEPARTMENTS, validators=[Optional()])
    sender = StringField('Sender', validators=[Optional(), Length(max=200)])
    recipient = StringField('Recipient', validators=[Optional(), Length(max=200)])
    subject = StringField('Subject / Summary', validators=[Optional(), Length(max=255)])
    keywords = StringField('Keywords (Tags)', validators=[Optional(), Length(max=512)])
    extracted_text = TextAreaField('Extracted Document Text', validators=[Optional()])
    submit = SubmitField('Save & Verify Document')


class DocumentSearchForm(FlaskForm):
    """Search & filter form for document listings."""
    class Meta:
        csrf = False

    q = StringField('Search query', validators=[Optional()])
    status = SelectField(
        'Status',
        choices=[
            ('all', 'All Statuses'),
            ('Pending', 'Pending (قيد الانتظار)'),
            ('Under Review', 'Under Review (قيد المراجعة)'),
            ('Approved', 'Approved (معتمد)'),
            ('Rejected', 'Rejected (مرفوض)'),
        ],
        validators=[Optional()],
    )
    category_id = SelectField('Category', coerce=int, validators=[Optional()])
    department = SelectField('Department', choices=[('all', 'All Departments')] + DEPARTMENTS[1:], validators=[Optional()])
    submit = SubmitField('Filter')
