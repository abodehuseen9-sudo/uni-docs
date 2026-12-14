"""
WTForms forms for the Document Generation Wizard:
- Official Letter
- Administrative Request
- Meeting Minutes
"""
from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SelectField, SubmitField
from wtforms.validators import DataRequired, Optional, Length

REQUEST_TYPES = [
    ('Leave Request', 'Leave Request (إجازة إدارية / سنوية)'),
    ('Budget Allocation', 'Budget Allocation (طلب مخصصات مالية)'),
    ('Equipment Requisition', 'Equipment Requisition (طلب أجهزة ومستلزمات)'),
    ('Conference Attendance', 'Conference Attendance (حضور مؤتمر علمي)'),
    ('Administrative Approval', 'Administrative Approval (موافقة إدارية رسمية)'),
    ('Service Transfer', 'Service Transfer (نقل وتكليف إداري)'),
    ('Other Request', 'Other Administrative Request (طلب إداري عام)'),
]

DEPARTMENTS = [
    ('Computer Engineering - Al-Nahrain University', 'Computer Engineering - Al-Nahrain University'),
]


class OfficialLetterForm(FlaskForm):
    """Form for drafting official university correspondence."""
    title = StringField('Document Title', validators=[DataRequired(), Length(max=255)])
    reference_number = StringField('Reference Number', validators=[Optional(), Length(max=100)])
    date = StringField('Date of Issuance', validators=[Optional(), Length(max=50)])
    from_dept = SelectField('Originating Department', choices=DEPARTMENTS, validators=[DataRequired()])
    from_name = StringField('Signer Name', validators=[DataRequired(), Length(max=150)])
    from_title = StringField('Signer Official Title', validators=[DataRequired(), Length(max=150)])
    recipient_name = StringField('Recipient Name', validators=[DataRequired(), Length(max=150)])
    recipient_title = StringField('Recipient Title', validators=[Optional(), Length(max=150)])
    recipient_dept = StringField('Recipient Department', validators=[Optional(), Length(max=150)])
    subject = StringField('Subject', validators=[DataRequired(), Length(max=255)])
    body = TextAreaField('Letter Body Text', validators=[DataRequired()])
    submit = SubmitField('Generate Document')


class AdminRequestForm(FlaskForm):
    """Form for administrative requests."""
    title = StringField('Request Title', validators=[DataRequired(), Length(max=255)])
    requester_name = StringField('Applicant Full Name', validators=[DataRequired(), Length(max=150)])
    requester_id = StringField('Staff / Student ID', validators=[DataRequired(), Length(max=100)])
    requester_dept = SelectField('Department / Unit', choices=DEPARTMENTS, validators=[DataRequired()])
    request_type = SelectField('Request Classification', choices=REQUEST_TYPES, validators=[DataRequired()])
    date = StringField('Date of Filing', validators=[Optional(), Length(max=50)])
    details = TextAreaField('Request Justification & Specifications', validators=[DataRequired()])
    supervisor_name = StringField('Assigned Department Supervisor / Approver', validators=[Optional(), Length(max=150)])
    submit = SubmitField('Generate Document')


class MeetingMinutesForm(FlaskForm):
    """Form for meeting minutes."""
    title = StringField('Document Record Title', validators=[DataRequired(), Length(max=255)])
    meeting_title = StringField('Council / Committee Meeting Title', validators=[DataRequired(), Length(max=255)])
    committee_name = StringField('Committee or Governing Body', validators=[DataRequired(), Length(max=200)])
    meeting_date = StringField('Meeting Date', validators=[Optional(), Length(max=50)])
    location = StringField('Location / Hall', validators=[Optional(), Length(max=150)])
    attendees = TextAreaField('Attendees List (comma or newline separated)', validators=[DataRequired()])
    agenda_items = TextAreaField('Agenda Items Discussed', validators=[DataRequired()])
    decisions = TextAreaField('Decisions, Resolutions & Action Items', validators=[DataRequired()])
    next_meeting_date = StringField('Next Scheduled Meeting Date', validators=[Optional(), Length(max=100)])
    secretary_name = StringField('Recording Secretary Name', validators=[DataRequired(), Length(max=150)])
    chairman_name = StringField('Committee Chairman Name', validators=[DataRequired(), Length(max=150)])
    submit = SubmitField('Generate Document')

