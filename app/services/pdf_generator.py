"""
PDF Generator Service using ReportLab.
Produces professional, university-grade administrative documents:
- Official Letters
- Administrative Requests
- Meeting Minutes
- Statistical Reports
"""
import io
from datetime import datetime
from typing import Dict, Any, Optional

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, KeepTogether
)
from reportlab.pdfgen import canvas


class NumberedCanvas(canvas.Canvas):
    """Canvas that computes total pages dynamically and adds professional header/footer."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor('#64748b'))

        # Running bottom footer
        footer_text = f"UniDocs Institutional Document Automation System  •  Page {self._pageNumber} of {page_count}"
        self.drawCentredString(A4[0] / 2.0, 25, footer_text)

        # Thin footer rule
        self.setStrokeColor(colors.HexColor('#e2e8f0'))
        self.setLineWidth(0.5)
        self.line(40, 36, A4[0] - 40, 36)

        self.restoreState()


class PDFGenerator:
    """Service to produce formatted PDF documents from structured template data."""

    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()

    def _setup_custom_styles(self):
        """Create custom typography styles matching design system."""
        # University title
        self.styles.add(ParagraphStyle(
            'UnivHeaderTitle',
            parent=self.styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=13,
            leading=16,
            textColor=colors.HexColor('#1e293b'),
            alignment=1,  # Center
        ))
        # University subtitle
        self.styles.add(ParagraphStyle(
            'UnivHeaderSub',
            parent=self.styles['Normal'],
            fontName='Helvetica',
            fontSize=8.5,
            leading=11,
            textColor=colors.HexColor('#64748b'),
            alignment=1,
        ))
        # Document Title
        self.styles.add(ParagraphStyle(
            'DocSubject',
            parent=self.styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=14,
            leading=18,
            textColor=colors.HexColor('#312e81'),  # Deep Indigo
            alignment=0,
            spaceAfter=8,
        ))
        # Section Heading
        self.styles.add(ParagraphStyle(
            'SectionHeader',
            parent=self.styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=10.5,
            leading=14,
            textColor=colors.HexColor('#4338ca'),
            spaceBefore=8,
            spaceAfter=4,
        ))
        # Body text
        self.styles.add(ParagraphStyle(
            'DocBody',
            parent=self.styles['Normal'],
            fontName='Helvetica',
            fontSize=9.5,
            leading=14.5,
            textColor=colors.HexColor('#1e293b'),
            spaceAfter=6,
        ))
        # Meta label & value
        self.styles.add(ParagraphStyle(
            'MetaLabel',
            parent=self.styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=8.5,
            leading=11,
            textColor=colors.HexColor('#475569'),
        ))
        self.styles.add(ParagraphStyle(
            'MetaVal',
            parent=self.styles['Normal'],
            fontName='Helvetica',
            fontSize=8.5,
            leading=11,
            textColor=colors.HexColor('#0f172a'),
        ))

    def _build_header(self, story, category_name="OFFICIAL ADMINISTRATIVE DOCUMENT"):
        """University emblem banner & institutional header."""
        header_text = [
            Paragraph("<b>UNIVERSITY OF ADMINISTRATIVE SCIENCES &amp; TECHNOLOGY</b>", self.styles['UnivHeaderTitle']),
            Paragraph("Computer Engineering - Al-Nahrain University", self.styles['UnivHeaderSub']),
            Paragraph("جامعة العلوم الإدارية والتقنية &bull; نظام المراسلات والوثائق الرسمية المعتمدة", self.styles['UnivHeaderSub']),
            Spacer(1, 8),
            HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#4338ca'), spaceAfter=8),
        ]
        story.extend(header_text)

    def generate_official_letter(self, data: Dict[str, Any]) -> bytes:
        """Generate PDF for an Official Letter."""
        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf, pagesize=A4,
            leftMargin=40, rightMargin=40,
            topMargin=40, bottomMargin=48
        )
        story = []
        self._build_header(story, "OFFICIAL CORRESPONDENCE")

        # Reference & Date Metadata Table
        ref_no = data.get('reference_number') or f"ADM-{datetime.utcnow().strftime('%Y%m')}-{data.get('id', '001')}"
        doc_date = data.get('date') or datetime.utcnow().strftime('%B %d, %Y')
        dept = data.get('from_dept') or 'Computer Engineering - Al-Nahrain University'

        meta_data = [
            [
                Paragraph("<b>Document Reference:</b>", self.styles['MetaLabel']),
                Paragraph(ref_no, self.styles['MetaVal']),
                Paragraph("<b>Date of Issuance:</b>", self.styles['MetaLabel']),
                Paragraph(str(doc_date), self.styles['MetaVal']),
            ],
            [
                Paragraph("<b>Originating Department:</b>", self.styles['MetaLabel']),
                Paragraph(dept, self.styles['MetaVal']),
                Paragraph("<b>Classification:</b>", self.styles['MetaLabel']),
                Paragraph("Official Correspondence (Confidential)", self.styles['MetaVal']),
            ]
        ]
        meta_table = Table(meta_data, colWidths=[130, 150, 100, 135])
        meta_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f8fafc')),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#f1f5f9')),
            ('PADDING', (0, 0), (-1, -1), 5),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        story.append(meta_table)
        story.append(Spacer(1, 14))

        # Recipient Block
        recip_name = data.get('recipient_name') or 'Esteemed Department Head'
        recip_title = data.get('recipient_title') or 'Head of Department'
        recip_dept = data.get('recipient_dept') or 'University Administration'
        recip_lines = [
            Paragraph("<b>TO:</b>", self.styles['SectionHeader']),
            Paragraph(f"<b>{recip_name}</b>", self.styles['DocBody']),
            Paragraph(f"{recip_title} &bull; {recip_dept}", self.styles['DocBody']),
            Spacer(1, 10),
        ]
        story.extend(recip_lines)

        # Subject Line
        subject = data.get('subject') or data.get('title') or 'Official Administrative Directive'
        story.append(Paragraph(f"<b>SUBJECT: {subject.upper()}</b>", self.styles['DocSubject']))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor('#cbd5e1'), spaceAfter=10))

        # Body Content
        body_text = data.get('body') or (
            "We hereby formally transmit this administrative communication in accordance with university "
            "regulations and academic governance protocols. Please review the directives stated herein "
            "and take all necessary operational actions in coordination with the relevant academic and "
            "administrative offices."
        )
        for paragraph in body_text.split('\n\n'):
            cleaned = paragraph.strip()
            if cleaned:
                story.append(Paragraph(cleaned, self.styles['DocBody']))
                story.append(Spacer(1, 4))

        story.append(Spacer(1, 20))

        # Sign-off & Signatures block
        from_name = data.get('from_name') or 'Dr. Administrator'
        from_title = data.get('from_title') or 'Head of Computer Engineering'
        from_dept = data.get('from_dept') or 'Computer Engineering - Al-Nahrain University'

        sig_data = [
            [
                Paragraph("<b>Prepared &amp; Verified By:</b>", self.styles['MetaLabel']),
                Paragraph("<b>Approved &amp; Issued By:</b>", self.styles['MetaLabel']),
            ],
            [
                Paragraph(f"{from_name}<br/>{from_title}<br/><i>{from_dept}</i>", self.styles['DocBody']),
                Paragraph("Office of the University President<br/>General Secretariat<br/><i>Official Digital Endorsement</i>", self.styles['DocBody']),
            ],
            [
                Paragraph("Signature: __________________________", self.styles['MetaLabel']),
                Paragraph("Seal &amp; Signature: __________________________", self.styles['MetaLabel']),
            ]
        ]
        sig_table = Table(sig_data, colWidths=[250, 265])
        sig_table.setStyle(TableStyle([
            ('LINEABOVE', (0, 0), (-1, 0), 0.5, colors.HexColor('#cbd5e1')),
            ('PADDING', (0, 0), (-1, -1), 6),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ]))
        story.append(KeepTogether(sig_table))

        doc.build(story, canvasmaker=NumberedCanvas)
        return buf.getvalue()

    def generate_admin_request(self, data: Dict[str, Any]) -> bytes:
        """Generate PDF for an Administrative Request Form."""
        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf, pagesize=A4,
            leftMargin=40, rightMargin=40,
            topMargin=40, bottomMargin=48
        )
        story = []
        self._build_header(story, "ADMINISTRATIVE REQUEST FORM")

        # Document Header
        title = data.get('title') or 'Formal Administrative Request'
        story.append(Paragraph(f"<b>{title.upper()}</b>", self.styles['DocSubject']))
        story.append(Spacer(1, 6))

        # Requester Information Grid
        req_name = data.get('requester_name') or 'Staff Member'
        req_id = data.get('requester_id') or 'EMP-2026-000'
        req_dept = data.get('requester_dept') or 'Computer Engineering - Al-Nahrain University'
        req_type = data.get('request_type') or 'General Request'
        req_date = data.get('date') or datetime.utcnow().strftime('%B %d, %Y')

        info_data = [
            [
                Paragraph("<b>Applicant Name:</b>", self.styles['MetaLabel']),
                Paragraph(req_name, self.styles['MetaVal']),
                Paragraph("<b>Staff / Student ID:</b>", self.styles['MetaLabel']),
                Paragraph(req_id, self.styles['MetaVal']),
            ],
            [
                Paragraph("<b>Department:</b>", self.styles['MetaLabel']),
                Paragraph(req_dept, self.styles['MetaVal']),
                Paragraph("<b>Request Date:</b>", self.styles['MetaLabel']),
                Paragraph(str(req_date), self.styles['MetaVal']),
            ],
            [
                Paragraph("<b>Request Category:</b>", self.styles['MetaLabel']),
                Paragraph(f"<b>{req_type}</b>", self.styles['MetaVal']),
                Paragraph("<b>Priority Level:</b>", self.styles['MetaLabel']),
                Paragraph("Standard Administrative Review", self.styles['MetaVal']),
            ]
        ]
        info_table = Table(info_data, colWidths=[120, 160, 110, 125])
        info_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f8fafc')),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#94a3b8')),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
            ('PADDING', (0, 0), (-1, -1), 5),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        story.append(info_table)
        story.append(Spacer(1, 14))

        # Request Details Section
        story.append(Paragraph("<b>1. Request Statement &amp; Justification:</b>", self.styles['SectionHeader']))
        details = data.get('details') or (
            "The applicant hereby formally requests approval for the administrative proceeding outlined above. "
            "All supporting documentation has been reviewed in compliance with university procedural regulations."
        )
        story.append(Paragraph(details, self.styles['DocBody']))
        story.append(Spacer(1, 14))

        # Review & Endorsement Block
        story.append(Paragraph("<b>2. Departmental Endorsement &amp; Decision:</b>", self.styles['SectionHeader']))
        sup_name = data.get('supervisor_name') or 'Department Head'
        review_data = [
            [
                Paragraph("<b>Supervisor Recommendation:</b>", self.styles['MetaLabel']),
                Paragraph("[  ] <b>APPROVED / RECOMMENDED</b> &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; [  ] <b>REJECTED / RETURNED</b>", self.styles['DocBody']),
            ],
            [
                Paragraph("<b>Supervisor Name:</b>", self.styles['MetaLabel']),
                Paragraph(f"{sup_name} &bull; <i>Department Authority</i>", self.styles['DocBody']),
            ],
            [
                Paragraph("<b>Administrative Notes:</b>", self.styles['MetaLabel']),
                Paragraph("Certified for inclusion in workflow record and departmental archival filing.", self.styles['DocBody']),
            ],
            [
                Paragraph("<b>Signature &amp; Date:</b>", self.styles['MetaLabel']),
                Paragraph("Signature: ______________________________ &nbsp;&nbsp;&nbsp;&nbsp; Date: _____________", self.styles['DocBody']),
            ]
        ]
        review_table = Table(review_data, colWidths=[150, 365])
        review_table.setStyle(TableStyle([
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#94a3b8')),
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f1f5f9')),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
            ('PADDING', (0, 0), (-1, -1), 6),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        story.append(KeepTogether(review_table))

        doc.build(story, canvasmaker=NumberedCanvas)
        return buf.getvalue()

    def generate_meeting_minutes(self, data: Dict[str, Any]) -> bytes:
        """Generate PDF for Meeting Minutes."""
        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf, pagesize=A4,
            leftMargin=40, rightMargin=40,
            topMargin=40, bottomMargin=48
        )
        story = []
        self._build_header(story, "OFFICIAL MEETING MINUTES")

        # Meeting Title
        m_title = data.get('meeting_title') or data.get('title') or 'Department Council Meeting Minutes'
        story.append(Paragraph(f"<b>{m_title.upper()}</b>", self.styles['DocSubject']))
        story.append(Spacer(1, 6))

        # Meeting Overview Grid
        m_date = data.get('meeting_date') or datetime.utcnow().strftime('%B %d, %Y')
        m_loc = data.get('location') or 'Council Chamber, Administration Building'
        comm = data.get('committee_name') or 'University Administrative Committee'

        meta_data = [
            [
                Paragraph("<b>Committee / Council:</b>", self.styles['MetaLabel']),
                Paragraph(comm, self.styles['MetaVal']),
                Paragraph("<b>Meeting Date:</b>", self.styles['MetaLabel']),
                Paragraph(str(m_date), self.styles['MetaVal']),
            ],
            [
                Paragraph("<b>Meeting Location:</b>", self.styles['MetaLabel']),
                Paragraph(m_loc, self.styles['MetaVal']),
                Paragraph("<b>Record Status:</b>", self.styles['MetaLabel']),
                Paragraph("Ratified Administrative Record", self.styles['MetaVal']),
            ]
        ]
        meta_table = Table(meta_data, colWidths=[130, 160, 100, 125])
        meta_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f8fafc')),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#f1f5f9')),
            ('PADDING', (0, 0), (-1, -1), 5),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        story.append(meta_table)
        story.append(Spacer(1, 12))

        # Attendees Block
        attendees = data.get('attendees') or 'All Committee Members Present'
        story.append(Paragraph("<b>1. Attendance Record:</b>", self.styles['SectionHeader']))
        story.append(Paragraph(attendees, self.styles['DocBody']))
        story.append(Spacer(1, 8))

        # Agenda Items
        agenda = data.get('agenda_items') or '1. Review of previous minutes\n2. Departmental resource allocations\n3. New administrative policies'
        story.append(Paragraph("<b>2. Agenda of Items Discussed:</b>", self.styles['SectionHeader']))
        for item in agenda.split('\n'):
            if item.strip():
                story.append(Paragraph(f"&bull; {item.strip()}", self.styles['DocBody']))
        story.append(Spacer(1, 8))

        # Decisions & Action Items
        decisions = data.get('decisions') or 'All proposals were unanimously endorsed and scheduled for implementation.'
        story.append(Paragraph("<b>3. Resolutions &amp; Decided Actions:</b>", self.styles['SectionHeader']))
        for line in decisions.split('\n'):
            if line.strip():
                story.append(Paragraph(line.strip(), self.styles['DocBody']))
        story.append(Spacer(1, 8))

        # Next meeting
        next_date = data.get('next_meeting_date') or 'To be announced by the Chairman'
        story.append(Paragraph(f"<b>Next Meeting Scheduled:</b> {next_date}", self.styles['DocBody']))
        story.append(Spacer(1, 16))

        # Signatures
        sec_name = data.get('secretary_name') or 'Committee Secretary'
        chair_name = data.get('chairman_name') or 'Committee Chairman'

        sig_data = [
            [
                Paragraph(f"<b>Recorded By:</b><br/>{sec_name}<br/><i>Committee Secretary</i><br/><br/>Signature: __________________________", self.styles['DocBody']),
                Paragraph(f"<b>Certified &amp; Approved By:</b><br/>{chair_name}<br/><i>Committee Chairman</i><br/><br/>Signature: __________________________", self.styles['DocBody']),
            ]
        ]
        sig_table = Table(sig_data, colWidths=[250, 265])
        sig_table.setStyle(TableStyle([
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f8fafc')),
            ('PADDING', (0, 0), (-1, -1), 8),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ]))
        story.append(KeepTogether(sig_table))

        doc.build(story, canvasmaker=NumberedCanvas)
        return buf.getvalue()

    def generate_pdf(self, template_type: str, data: Dict[str, Any]) -> bytes:
        """Route to appropriate template generator."""
        t = (template_type or '').lower().replace('-', '_')
        if 'letter' in t or 'official' in t:
            return self.generate_official_letter(data)
        elif 'request' in t or 'admin' in t:
            return self.generate_admin_request(data)
        elif 'minute' in t or 'meeting' in t:
            return self.generate_meeting_minutes(data)
        else:
            return self.generate_official_letter(data)

    def generate_report(self, stats: Dict[str, Any]) -> bytes:
        """Generate PDF summary report for administrative dashboard."""
        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf, pagesize=A4,
            leftMargin=40, rightMargin=40,
            topMargin=40, bottomMargin=48
        )
        story = []
        self._build_header(story, "SYSTEM STATISTICAL REPORT")

        story.append(Paragraph("<b>EXECUTIVE DASHBOARD AUDIT REPORT</b>", self.styles['DocSubject']))
        story.append(Paragraph(f"Generated on {datetime.utcnow().strftime('%B %d, %Y at %H:%M UTC')}", self.styles['UnivHeaderSub']))
        story.append(Spacer(1, 14))

        # KPI Summary Table
        kpi_data = [
            [Paragraph("<b>Metric</b>", self.styles['MetaLabel']), Paragraph("<b>Quantity</b>", self.styles['MetaLabel'])],
            [Paragraph("Total Documents Archived", self.styles['DocBody']), Paragraph(str(stats.get('total_docs', 0)), self.styles['DocBody'])],
            [Paragraph("Documents Pending Review", self.styles['DocBody']), Paragraph(str(stats.get('pending', 0)), self.styles['DocBody'])],
            [Paragraph("Documents Under Review", self.styles['DocBody']), Paragraph(str(stats.get('under_review', 0)), self.styles['DocBody'])],
            [Paragraph("Approved & Certified Documents", self.styles['DocBody']), Paragraph(str(stats.get('approved', 0)), self.styles['DocBody'])],
            [Paragraph("Rejected / Disapproved Documents", self.styles['DocBody']), Paragraph(str(stats.get('rejected', 0)), self.styles['DocBody'])],
        ]
        kpi_table = Table(kpi_data, colWidths=[350, 165])
        kpi_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e0e7ff')),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#6366f1')),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
            ('PADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(kpi_table)

        doc.build(story, canvasmaker=NumberedCanvas)
        return buf.getvalue()

