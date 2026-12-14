"""
Word Generator Service using python-docx.
Produces formatted DOCX documents equivalent to the ReportLab PDF templates:
- Official Letter
- Administrative Request
- Meeting Minutes
"""
import io
from datetime import datetime
from typing import Dict, Any

import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn


def set_cell_background(cell, color_hex: str):
    """Set background color of a table cell."""
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>')
    tc_pr.append(shd)


def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    """Set inner margins (padding) for a table cell."""
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tc_pr.append(tc_mar)


class WordGenerator:
    """Service to produce structured Word (.docx) files matching the university templates."""

    def _apply_header(self, doc, category_title: str):
        """Add institutional university header."""
        # Top title
        h = doc.add_paragraph()
        h.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = h.add_run("UNIVERSITY OF ADMINISTRATIVE SCIENCES & TECHNOLOGY\n")
        run.bold = True
        run.font.size = Pt(13)
        run.font.color.rgb = RGBColor(0x1e, 0x29, 0x3b)

        run_sub = h.add_run("Computer Engineering - Al-Nahrain University\n")
        run_sub.font.size = Pt(9)
        run_sub.font.color.rgb = RGBColor(0x64, 0x74, 0x8b)

        run_ar = h.add_run("جامعة العلوم الإدارية والتقنية — نظام المراسلات والوثائق الرسمية المعتمدة\n")
        run_ar.font.size = Pt(9)
        run_ar.font.color.rgb = RGBColor(0x64, 0x74, 0x8b)

        # Category badge line
        p_badge = doc.add_paragraph()
        p_badge.alignment = WD_ALIGN_PARAGRAPH.CENTER
        badge_run = p_badge.add_run(f"★  {category_title.upper()}  ★")
        badge_run.bold = True
        badge_run.font.size = Pt(10)
        badge_run.font.color.rgb = RGBColor(0x43, 0x38, 0xca)

        # Border separator
        p_line = doc.add_paragraph()
        p_line_run = p_line.add_run("―" * 58)
        p_line_run.font.color.rgb = RGBColor(0x43, 0x38, 0xca)
        p_line.alignment = WD_ALIGN_PARAGRAPH.CENTER

    def generate_official_letter(self, data: Dict[str, Any]) -> bytes:
        """Create DOCX for an Official Letter."""
        doc = docx.Document()

        # Set page margins to 1 inch
        for section in doc.sections:
            section.top_margin = Inches(0.8)
            section.bottom_margin = Inches(0.8)
            section.left_margin = Inches(0.8)
            section.right_margin = Inches(0.8)

        self._apply_header(doc, "Official Correspondence")

        ref_no = data.get('reference_number') or f"REF-{datetime.utcnow().strftime('%Y%m')}-{data.get('id', '001')}"
        doc_date = data.get('date') or datetime.utcnow().strftime('%B %d, %Y')
        from_dept = data.get('from_dept') or 'Computer Engineering - Al-Nahrain University'

        # Metadata table
        table = doc.add_table(rows=2, cols=2)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False

        r0c0 = table.cell(0, 0)
        r0c0.paragraphs[0].add_run("Reference Number: ").bold = True
        r0c0.paragraphs[0].add_run(ref_no)
        set_cell_background(r0c0, "F8FAFC")
        set_cell_margins(r0c0)

        r0c1 = table.cell(0, 1)
        r0c1.paragraphs[0].add_run("Date: ").bold = True
        r0c1.paragraphs[0].add_run(str(doc_date))
        set_cell_background(r0c1, "F8FAFC")
        set_cell_margins(r0c1)

        r1c0 = table.cell(1, 0)
        r1c0.paragraphs[0].add_run("Department: ").bold = True
        r1c0.paragraphs[0].add_run(from_dept)
        set_cell_background(r1c0, "F8FAFC")
        set_cell_margins(r1c0)

        r1c1 = table.cell(1, 1)
        r1c1.paragraphs[0].add_run("Security Classification: ").bold = True
        r1c1.paragraphs[0].add_run("Official Record")
        set_cell_background(r1c1, "F8FAFC")
        set_cell_margins(r1c1)

        doc.add_paragraph()  # spacer

        # Recipient
        recip_name = data.get('recipient_name') or 'Esteemed Colleague'
        recip_title = data.get('recipient_title') or 'Faculty / Administration Head'
        recip_dept = data.get('recipient_dept') or 'University Administration'

        p_to = doc.add_paragraph()
        p_to.add_run("TO:\n").bold = True
        p_to.add_run(f"{recip_name}\n").bold = True
        p_to.add_run(f"{recip_title} • {recip_dept}")

        # Subject
        subject = data.get('subject') or data.get('title') or 'Administrative Directive'
        p_subj = doc.add_paragraph()
        r_subj = p_subj.add_run(f"SUBJECT: {subject.upper()}")
        r_subj.bold = True
        r_subj.font.size = Pt(12)
        r_subj.font.color.rgb = RGBColor(0x31, 0x2e, 0x81)

        # Body
        body_text = data.get('body') or (
            "We hereby formally transmit this administrative communication in accordance with university "
            "regulations and academic governance protocols. Please review the directives stated herein "
            "and take all necessary operational actions in coordination with the relevant academic and "
            "administrative offices."
        )
        for paragraph in body_text.split('\n\n'):
            if paragraph.strip():
                p = doc.add_paragraph(paragraph.strip())
                p.paragraph_format.line_spacing = 1.2
                p.paragraph_format.space_after = Pt(8)

        # Signatures
        doc.add_paragraph()  # spacer
        from_name = data.get('from_name') or 'Dr. Administrator'
        from_title = data.get('from_title') or 'Head of Computer Engineering'

        sig_table = doc.add_table(rows=1, cols=2)
        sig_table.alignment = WD_TABLE_ALIGNMENT.CENTER
        c0 = sig_table.cell(0, 0)
        c0.paragraphs[0].add_run("Prepared & Issued By:\n").bold = True
        c0.paragraphs[0].add_run(f"{from_name}\n{from_title}\n\nSignature: _________________________")
        set_cell_background(c0, "F8FAFC")
        set_cell_margins(c0)

        c1 = sig_table.cell(0, 1)
        c1.paragraphs[0].add_run("Certified & Endorsed By:\n").bold = True
        c1.paragraphs[0].add_run("Office of the University President\nGeneral Secretariat\n\nOfficial Seal & Stamp: ______________")
        set_cell_background(c1, "F8FAFC")
        set_cell_margins(c1)

        buf = io.BytesIO()
        doc.save(buf)
        return buf.getvalue()

    def generate_admin_request(self, data: Dict[str, Any]) -> bytes:
        """Create DOCX for an Administrative Request."""
        doc = docx.Document()
        for section in doc.sections:
            section.top_margin = Inches(0.8)
            section.bottom_margin = Inches(0.8)
            section.left_margin = Inches(0.8)
            section.right_margin = Inches(0.8)

        self._apply_header(doc, "Administrative Request Form")

        title = data.get('title') or 'Formal Administrative Request'
        p_t = doc.add_paragraph()
        r = p_t.add_run(f"REQUEST TITLE: {title.upper()}")
        r.bold = True
        r.font.size = Pt(12)
        r.font.color.rgb = RGBColor(0x31, 0x2e, 0x81)

        # Requester details
        req_name = data.get('requester_name') or 'Staff Member'
        req_id = data.get('requester_id') or 'EMP-001'
        req_dept = data.get('requester_dept') or 'Computer Engineering - Al-Nahrain University'
        req_type = data.get('request_type') or 'General Request'
        req_date = data.get('date') or datetime.utcnow().strftime('%B %d, %Y')

        table = doc.add_table(rows=3, cols=2)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER

        cells = [
            ("Applicant Name:", req_name, "Staff / Student ID:", req_id),
            ("Department / Unit:", req_dept, "Filing Date:", str(req_date)),
            ("Request Category:", req_type, "Workflow Route:", "Direct Departmental Sign-off"),
        ]
        for row_idx, (l1, v1, l2, v2) in enumerate(cells):
            c0 = table.cell(row_idx, 0)
            c0.paragraphs[0].add_run(f"{l1} ").bold = True
            c0.paragraphs[0].add_run(v1)
            set_cell_background(c0, "F8FAFC")
            set_cell_margins(c0)

            c1 = table.cell(row_idx, 1)
            c1.paragraphs[0].add_run(f"{l2} ").bold = True
            c1.paragraphs[0].add_run(v2)
            set_cell_background(c1, "F8FAFC")
            set_cell_margins(c1)

        doc.add_paragraph()

        # Details
        p_sec1 = doc.add_paragraph()
        p_sec1.add_run("1. Request Description & Justification:\n").bold = True
        details = data.get('details') or (
            "The applicant hereby formally submits this request in accordance with university administrative regulations."
        )
        doc.add_paragraph(details)

        doc.add_paragraph()

        # Supervisor Endorsement
        p_sec2 = doc.add_paragraph()
        p_sec2.add_run("2. Departmental Recommendation & Approval:\n").bold = True
        sup_name = data.get('supervisor_name') or 'Department Supervisor'

        sup_table = doc.add_table(rows=2, cols=1)
        c = sup_table.cell(0, 0)
        c.paragraphs[0].add_run("[  ] APPROVED / RECOMMENDED            [  ] REJECTED / RETURNED\n").bold = True
        c.paragraphs[0].add_run(f"Department Authority: {sup_name}\nAdministrative Remarks: Certified for workflow record.")
        set_cell_background(c, "F1F5F9")
        set_cell_margins(c)

        c2 = sup_table.cell(1, 0)
        c2.paragraphs[0].add_run("Supervisor Signature: ____________________________       Date: ______________")
        set_cell_background(c2, "F8FAFC")
        set_cell_margins(c2)

        buf = io.BytesIO()
        doc.save(buf)
        return buf.getvalue()

    def generate_meeting_minutes(self, data: Dict[str, Any]) -> bytes:
        """Create DOCX for Meeting Minutes."""
        doc = docx.Document()
        for section in doc.sections:
            section.top_margin = Inches(0.8)
            section.bottom_margin = Inches(0.8)
            section.left_margin = Inches(0.8)
            section.right_margin = Inches(0.8)

        self._apply_header(doc, "Official Meeting Minutes")

        m_title = data.get('meeting_title') or data.get('title') or 'Council Meeting Minutes'
        p_t = doc.add_paragraph()
        r = p_t.add_run(m_title.upper())
        r.bold = True
        r.font.size = Pt(13)
        r.font.color.rgb = RGBColor(0x31, 0x2e, 0x81)

        m_date = data.get('meeting_date') or datetime.utcnow().strftime('%B %d, %Y')
        m_loc = data.get('location') or 'Administrative Conference Hall'
        comm = data.get('committee_name') or 'University Council'

        table = doc.add_table(rows=2, cols=2)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER

        table.cell(0, 0).paragraphs[0].add_run("Committee: ").bold = True
        table.cell(0, 0).paragraphs[0].add_run(comm)
        set_cell_background(table.cell(0, 0), "F8FAFC")
        set_cell_margins(table.cell(0, 0))

        table.cell(0, 1).paragraphs[0].add_run("Date: ").bold = True
        table.cell(0, 1).paragraphs[0].add_run(str(m_date))
        set_cell_background(table.cell(0, 1), "F8FAFC")
        set_cell_margins(table.cell(0, 1))

        table.cell(1, 0).paragraphs[0].add_run("Location: ").bold = True
        table.cell(1, 0).paragraphs[0].add_run(m_loc)
        set_cell_background(table.cell(1, 0), "F8FAFC")
        set_cell_margins(table.cell(1, 0))

        table.cell(1, 1).paragraphs[0].add_run("Status: ").bold = True
        table.cell(1, 1).paragraphs[0].add_run("Ratified Minutes")
        set_cell_background(table.cell(1, 1), "F8FAFC")
        set_cell_margins(table.cell(1, 1))

        doc.add_paragraph()

        # Attendees
        p_att = doc.add_paragraph()
        p_att.add_run("1. Attendance:\n").bold = True
        doc.add_paragraph(data.get('attendees') or 'All voting committee members attended.')

        # Agenda
        p_ag = doc.add_paragraph()
        p_ag.add_run("2. Agenda Items:\n").bold = True
        agenda = data.get('agenda_items') or 'Item 1. Approval of prior minutes\nItem 2. Budgetary review\nItem 3. Faculty affairs'
        for itm in agenda.split('\n'):
            if itm.strip():
                doc.add_paragraph(f"• {itm.strip()}")

        # Decisions
        p_dec = doc.add_paragraph()
        p_dec.add_run("3. Resolutions & Decisions:\n").bold = True
        decisions = data.get('decisions') or 'All submitted agenda resolutions were duly passed by the committee.'
        for d in decisions.split('\n'):
            if d.strip():
                doc.add_paragraph(d.strip())

        next_date = data.get('next_meeting_date') or 'To be announced'
        doc.add_paragraph(f"Next Meeting Scheduled: {next_date}").bold = True

        doc.add_paragraph()

        # Signatures
        sec = data.get('secretary_name') or 'Committee Secretary'
        chair = data.get('chairman_name') or 'Committee Chairman'

        sig_table = doc.add_table(rows=1, cols=2)
        sig_table.alignment = WD_TABLE_ALIGNMENT.CENTER
        c0 = sig_table.cell(0, 0)
        c0.paragraphs[0].add_run(f"Minutes Recorded By:\n{sec}\nSecretary\n\nSignature: ___________________")
        set_cell_background(c0, "F8FAFC")
        set_cell_margins(c0)

        c1 = sig_table.cell(0, 1)
        c1.paragraphs[0].add_run(f"Certified & Approved By:\n{chair}\nChairman\n\nSignature: ___________________")
        set_cell_background(c1, "F8FAFC")
        set_cell_margins(c1)

        buf = io.BytesIO()
        doc.save(buf)
        return buf.getvalue()

    def generate_docx(self, template_type: str, data: Dict[str, Any]) -> bytes:
        """Route to appropriate DOCX generator."""
        t = (template_type or '').lower().replace('-', '_')
        if 'letter' in t or 'official' in t:
            return self.generate_official_letter(data)
        elif 'request' in t or 'admin' in t:
            return self.generate_admin_request(data)
        elif 'minute' in t or 'meeting' in t:
            return self.generate_meeting_minutes(data)
        else:
            return self.generate_official_letter(data)

