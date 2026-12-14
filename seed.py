"""
Database seed script for University Document Automation System.
Seeds:
- 6 standard university categories
- Admin and staff demo accounts
- 50 realistic administrative documents across categories, departments, and workflow statuses
- Full audit history trails and workflow review queue entries
- Generated documents samples
"""
import os
import random
from datetime import datetime, timedelta
from sqlalchemy import inspect, text
from app import create_app, db
from app.models import User, Category, Document, WorkflowEntry, DocumentHistory, GeneratedDocument

DEFAULT_DEPARTMENT = 'Computer Engineering - Al-Nahrain University'

CATEGORIES = [
    (1, 'Official Correspondence', 'المراسلات الرسمية'),
    (2, 'Administrative Requests', 'الطلبات الإدارية'),
    (3, 'Meeting Minutes', 'محاضر الاجتماعات'),
    (4, 'Academic Documents', 'الوثائق الأكاديمية'),
    (5, 'Human Resources Documents', 'وثائق الموارد البشرية'),
    (6, 'Financial Documents', 'الوثائق المالية'),
]

USERS = [
    {
        'full_name': 'System Administrator',
        'username': 'admin',
        'email': 'admin@university.edu',
        'password': 'admin123',
        'role': 'admin',
        'department': DEFAULT_DEPARTMENT,
        'status': 'approved',
    },
    {
        'full_name': 'Abdullah (Project Owner)',
        'username': '3bod',
        'email': '3bod@university.edu',
        'password': 'admin123',
        'role': 'admin',
        'department': DEFAULT_DEPARTMENT,
        'status': 'approved',
    },
    {
        'full_name': 'Super Administrator',
        'username': 'htttattt588',
        'email': 'htttattt588@gmail.com',
        'password': 'bl]vTg]A7jyBhv)>',
        'role': 'super_admin',
        'department': DEFAULT_DEPARTMENT,
        'status': 'approved',
    },
    {
        'full_name': 'HR Officer',
        'username': 'staff_hr',
        'email': 'hr@university.edu',
        'password': 'staff123',
        'role': 'staff',
        'department': DEFAULT_DEPARTMENT,
        'status': 'approved',
    },
    {
        'full_name': 'Academic Affairs Coordinator',
        'username': 'staff_academic',
        'email': 'academic@university.edu',
        'password': 'staff123',
        'role': 'staff',
        'department': DEFAULT_DEPARTMENT,
        'status': 'approved',
    },
    {
        'full_name': 'Financial Comptroller',
        'username': 'staff_finance',
        'email': 'finance@university.edu',
        'password': 'staff123',
        'role': 'staff',
        'department': DEFAULT_DEPARTMENT,
        'status': 'approved',
    },
]

DEPARTMENTS = [
    DEFAULT_DEPARTMENT,
]

SEED_DOCUMENTS_DATA = [
    # 1. Official Correspondence
    ("Formal Notice of Fall Semester Academic Senate Session", "CORR-2026-001", 1, "Academic Affairs", "Office of the Rector", "All Academic Deans", "Official convocation of the university senate assembly to ratify academic calendars and faculty promotions.", "senate, convocation, academic calendar, council, administration"),
    ("Directive on Cybersecurity Protocols for University Systems", "CORR-2026-002", 1, "Computer Science & IT", "Chief Information Officer", "Department Chairs", "Institutional directives mandating multi-factor authentication and quarterly data backup audits.", "cybersecurity, compliance, it policy, authentication, audit"),
    ("Partnership Agreement with National Research Council", "CORR-2026-003", 1, "General Administration", "Vice Chancellor of Research", "Director of Research Council", "Memorandum of understanding outlining collaborative grant funding and shared laboratory facilities.", "partnership, research grant, agreement, mou, collaboration"),
    ("Official Transmittal of University Annual Accreditation Report", "CORR-2026-004", 1, "Academic Affairs", "Quality Assurance Board", "Ministry of Higher Education", "Formal submission of the comprehensive institutional self-study and accreditation evaluation report.", "accreditation, quality assurance, report, compliance, ministry"),
    ("Notification of Campus Energy Conservation Measures", "CORR-2026-005", 1, "General Administration", "Facilities Management Directorate", "All Campus Units", "Guidelines regarding winter HVAC operational schedules and eco-friendly lighting retrofits.", "facilities, conservation, campus, guidelines, operations"),
    ("Announcement of Distinguished Teaching Excellence Awards", "CORR-2026-006", 1, "Academic Affairs", "University President", "University Community", "Official communique honoring distinguished pedagogical achievements of faculty members for 2025/2026.", "awards, faculty, recognition, teaching excellence, congratulations"),
    ("Directive Regarding Research Sabbatical Applications", "CORR-2026-007", 1, "Academic Affairs", "Dean of Academic Affairs", "Senior Faculty Members", "Procedural guidelines, deadlines, and eligible criteria for 2027 faculty research sabbaticals.", "sabbatical, research, guidelines, criteria, deadline"),
    ("Inter-Departmental Communication Protocol Update", "CORR-2026-008", 1, "General Administration", "Registrar Office", "Faculty Secretaries", "Standardized electronic routing procedures for official memoranda and decree archiving.", "protocol, memoranda, routing, electronic filing, archiving"),

    # 2. Administrative Requests
    ("Procurement Requisition for High-Performance Computing Cluster", "REQ-2026-101", 2, "Computer Science & IT", "Dr. Tariq Al-Husseini", "Procurement Committee", "Request for tender authorization to acquire GPU nodes for advanced machine learning research.", "procurement, gpu cluster, ai research, hardware, tender"),
    ("Application for Departmental Conference Travel Grant", "REQ-2026-102", 2, "Faculty of Engineering", "Prof. Layla Mansour", "Dean of Engineering", "Request for travel funding and per diem allowance to present paper at IEEE Global Engineering Summit.", "travel grant, conference, ieee, funding, paper presentation"),
    ("Emergency Laboratory Safety Ventilation Upgrade Request", "REQ-2026-103", 2, "Faculty of Engineering", "Chemical Engineering Dept", "Campus Safety Board", "Urgent request to overhaul fume hoods and hazardous gas filtration systems in building 4.", "safety, ventilation, fume hood, maintenance, hazardous"),
    ("Faculty Laptop Refresh Program Allocation Request", "REQ-2026-104", 2, "Computer Science & IT", "IT Support Supervisor", "Finance & Budget", "Formal petition for budget authorization to replace 45 aging departmental workstations.", "workstations, budget request, it support, hardware refresh"),
    ("Classroom Booking for Regional AI Hackathon", "REQ-2026-105", 2, "Computer Science & IT", "Student Activities Advisor", "Registrar Operations", "Request for auditorium and multi-purpose hall reservation over the weekend for 250 participants.", "auditorium booking, hackathon, student event, reservation"),
    ("Request for Temporary Teaching Assistant Authorization", "REQ-2026-106", 2, "Academic Affairs", "Head of Mathematics Dept", "Human Resources", "Request to engage two graduate teaching assistants to support surging calculus enrollment.", "teaching assistant, graduate support, staffing, calculus, request"),
    ("Campus Parking Pass Exception for Visiting Scholars", "REQ-2026-107", 2, "General Administration", "International Relations Office", "Security Directorate", "Request for designated priority parking permits for visiting European exchange researchers.", "parking permit, visiting scholars, exchange program, security"),
    ("Request for Subscription Renewal to IEEE & Springer Nature", "REQ-2026-108", 2, "Academic Affairs", "Head Librarian", "Comptroller Office", "Annual electronic journal database access licensing subscription renewal requisition.", "library, subscriptions, ieee, journals, digital database"),

    # 3. Meeting Minutes
    ("Minutes of 48th University Senate Regular Session", "MIN-2026-201", 3, "Academic Affairs", "Dr. Salma Khoury (Secretary)", "University Council Members", "Deliberations on new software engineering curriculum, doctoral admission quotas, and library budget.", "senate minutes, quorum, curriculum revision, resolutions, vote"),
    ("Department of Computer Science Curriculum Committee Minutes", "MIN-2026-202", 3, "Computer Science & IT", "Curriculum Committee Secretary", "Department Faculty", "Detailed review and unanimous endorsement of new Artificial Intelligence and Data Science concentrations.", "curriculum committee, minutes, ai concentration, elective courses"),
    ("Campus Safety & Risk Management Committee Proceedings", "MIN-2026-203", 3, "General Administration", "Health & Safety Officer", "Safety Committee", "Assessment of fire drill outcomes, chemical storage audits, and security surveillance camera upgrades.", "safety committee, fire drill, risk assessment, minutes, audit"),
    ("Faculty Council Executive Meeting Minutes - March 2026", "MIN-2026-204", 3, "Faculty of Engineering", "Executive Secretary", "Dean and Department Heads", "Review of mid-term examinations schedule, ABET accreditation milestones, and senior capstone projects.", "faculty council, exam schedule, abet, capstone, resolutions"),
    ("Finance & Investment Advisory Board Minutes", "MIN-2026-205", 3, "Finance & Budget", "Chief Financial Officer", "Board of Trustees Committee", "Quarterly endowment yield review, capital projects budget variances, and fiscal surplus allocation.", "endowment, investment, budget variance, audit, financial minutes"),
    ("Doctoral Defense Committee Evaluation Minutes", "MIN-2026-206", 3, "Academic Affairs", "Defense Committee Chair", "Graduate Studies Dean", "Formal examination and unanimous pass recommendation for PhD dissertation in Computer Vision.", "dissertation defense, doctoral, viva voce, examination committee, pass"),
    ("Strategic Planning Steering Group Session Minutes", "MIN-2026-207", 3, "General Administration", "Planning Officer", "Steering Committee", "Mid-term review of University Vision 2030 key performance indicators and digital transformation targets.", "strategic plan, vision 2030, kpi review, minutes, digital transformation"),
    ("Staff Grievance & Arbitration Committee Minutes", "MIN-2026-208", 3, "Human Resources", "Arbitration Secretary", "HR Director", "Proceedings on staff workload equalization requests and equitable overtime compensation resolutions.", "grievance, arbitration, overtime, workplace equity, resolutions"),

    # 4. Academic Documents
    ("Official Academic Transcript Certification for Alumni", "ACAD-2026-301", 4, "Academic Affairs", "Office of Registrar", "Credential Evaluation Services", "Certified record of courses, grade point average, and bachelor degree conferral in Software Engineering.", "transcript, gpa, credit hours, degree conferral, registrar"),
    ("Syllabus & Course Catalog: Advanced Natural Language Processing", "ACAD-2026-302", 4, "Computer Science & IT", "Prof. Hisham Zaid", "Enrolled Graduate Students", "Course syllabus outlining lecture topics, laboratory assignments, grading rubric, and NLP prerequisites.", "syllabus, natural language processing, coursework, grading, credits"),
    ("Graduate Studies Thesis Submission & Defense Protocol", "ACAD-2026-303", 4, "Academic Affairs", "Dean of Graduate Studies", "Prospective Master Candidates", "Formatting guidelines, anti-plagiarism verification procedures, and committee submission deadlines.", "thesis guidelines, master degree, anti-plagiarism, defense timeline"),
    ("Dean's Honors List Certification - Academic Year 2025/2026", "ACAD-2026-304", 4, "Computer Science & IT", "Dean of Computer Science", "Honored Undergraduates", "Formal recognition of undergraduate scholars achieving cumulative grade point average of 3.85 or higher.", "honors list, academic distinction, excellence, gpa, certificate"),
    ("Academic Integrity Policy & Plagiarism Sanctions Charter", "ACAD-2026-305", 4, "Academic Affairs", "Academic Disciplinary Council", "All Enrolled Students", "Institutional policy regarding academic misconduct, generative AI disclosure guidelines, and tribunal penalties.", "academic integrity, honor code, generative ai policy, sanctions"),
    ("Comprehensive Examination Guidelines for PhD Candidates", "ACAD-2026-306", 4, "Faculty of Engineering", "Graduate Studies Committee", "Doctoral Researchers", "Procedures, reading lists, and grading criteria for the doctoral qualifying examination.", "qualifying exam, doctoral, comprehensive, criteria, reading list"),
    ("Credit Transfer Equivalency Evaluation Report", "ACAD-2026-307", 4, "Academic Affairs", "Credit Transfer Officer", "Admissions Directorate", "Formal equivalency assessment for 24 credits transferred from an accredited international institution.", "credit transfer, equivalency, transcript audit, admissions"),
    ("Undergraduate Capstone Project Guidelines & Rubric", "ACAD-2026-308", 4, "Computer Science & IT", "Capstone Coordinator", "Senior Engineering Students", "Deliverables schedule, design milestone expectations, and evaluation rubric for graduation projects.", "capstone, graduation project, design review, rubric, evaluation"),

    # 5. Human Resources Documents
    ("Full-Time Faculty Employment Contract Renewal - Associate Professor", "HR-2026-401", 5, "Human Resources", "Director of Human Resources", "Dr. Zaid Al-Qadi", "Standard institutional employment agreement detailing annual compensation, teaching obligations, and healthcare benefits.", "employment contract, compensation, associate professor, benefits, appointment"),
    ("Annual Academic Performance Evaluation & Merit Rating", "HR-2026-402", 5, "Human Resources", "Faculty Evaluation Panel", "Department Chair", "Peer review scores, student evaluation metrics, and research publication output assessment for 2025/2026.", "performance evaluation, faculty review, merit rating, research metrics"),
    ("Authorization of Paid Academic Sabbatical Leave", "HR-2026-403", 5, "Human Resources", "Human Resources Directorate", "Prof. Mona Mansoor", "Official certificate granting one academic year of paid research leave with full pension accrual.", "sabbatical leave, approval, salary continuity, pension, hr certificate"),
    ("Employee Onboarding Checklist & Institutional Credentials", "HR-2026-404", 5, "Human Resources", "Talent Acquisition Coordinator", "New Administrative Staff", "Verification of credentials, payroll direct deposit setup, health insurance enrollment, and ID issuance.", "onboarding, employee id, payroll, direct deposit, insurance"),
    ("Notification of Promotion to Senior Lecturer Rank", "HR-2026-405", 5, "Human Resources", "University Promotion Board", "Eng. Karim Haddad", "Certificate of academic rank promotion reflecting pedagogical contributions and department committee service.", "promotion, academic rank, senior lecturer, salary adjustment"),
    ("Campus Health & Group Medical Insurance Coverage Summary", "HR-2026-406", 5, "Human Resources", "Benefits Manager", "All University Employees", "Overview of annual coverage limits, in-network hospital providers, and prescription drug co-pays.", "health insurance, employee benefits, medical network, coverage"),
    ("Exit Clearance & Handover Formalities Protocol", "HR-2026-407", 5, "Human Resources", "HR Offboarding Specialist", "Departing Personnel", "Departmental sign-offs for library returns, key recovery, server credential revoking, and final severance disbursement.", "offboarding, exit clearance, final settlement, asset handover"),
    ("Workplace Non-Discrimination & Harassment Prevention Policy", "HR-2026-408", 5, "Human Resources", "Chief Compliance Officer", "University Workforce", "Guidelines upholding an inclusive, equitable, and safe academic working environment for all staff.", "compliance, workplace policy, anti-harassment, equity, hr rules"),

    # 6. Financial Documents
    ("Quarterly Operating Budget Allocation & Variance Statement", "FIN-2026-501", 6, "Finance & Budget", "Comptroller Office", "Executive Leadership", "Summary of expenditure against approved operational budget for Q1 2026 across all academic colleges.", "budget variance, operational budget, expenditure, fiscal balance"),
    ("Research Laboratory Equipment Purchase Invoice & Payment Release", "FIN-2026-502", 6, "Finance & Budget", "Accounts Payable Lead", "Biosciences Lab Director", "Voucher certifying delivery, technical acceptance, and wire transfer release for spectrophotometer.", "invoice, accounts payable, wire transfer, lab equipment, payment"),
    ("Annual External Audit Report & Financial Statements", "FIN-2026-503", 6, "Finance & Budget", "Independent Audit Firm", "Board of Trustees Audit Committee", "Clean audit opinion certifying balance sheet accuracy, grant fund utilization, and internal controls.", "audit report, balance sheet, financial statement, internal controls, certified"),
    ("Tuition Fee Schedule & Student Payment Plan Regulations", "FIN-2026-504", 6, "Finance & Budget", "Bursar Directorate", "Admissions & Students", "Approved per-credit tuition rates, installment calendar, lab fee structure, and scholarship fee waivers.", "tuition, bursar, payment plan, fee schedule, installments"),
    ("Faculty Research Grant Fund Disbursement Voucher", "FIN-2026-505", 6, "Finance & Budget", "Sponsored Projects Office", "Principal Investigator", "Authorization of second tranche disbursement totaling $45,000 for autonomous robotics grant.", "grant disbursement, sponsored research, voucher, funding release"),
    ("Annual University Endowment Fund Performance Summary", "FIN-2026-506", 6, "Finance & Budget", "Endowment Portfolio Manager", "Investment Committee", "Detailed asset allocation breakdown, capital appreciation yields, and scholarship distribution totals.", "endowment, investment yield, asset allocation, capital fund"),
    ("Campus Utility & Energy Procurement Settlement Statement", "FIN-2026-507", 6, "Finance & Budget", "Accounts Payable Lead", "Facilities Directorate", "Consolidated monthly billing reconciliation for campus electrical grid consumption and fiber connectivity.", "utility billing, reconciliation, accounts payable, facilities"),
    ("Petty Cash Replenishment & Minor Expense Audit", "FIN-2026-508", 6, "Finance & Budget", "Treasury Accountant", "Administrative Dean Office", "Audit of incidental office supplies, catering receipts, and cash float balancing verification.", "petty cash, expense receipts, audit, ledger reconciliation"),
    ("Capital Construction Project Expenditure Certificate", "FIN-2026-509", 6, "Finance & Budget", "Senior Project Auditor", "Contracting Consortium", "Milestone completion certificate and progress payment authorization for new Student Innovation Hub.", "capital expenditure, milestone certificate, construction payment, progress report"),
    ("Departmental Operational Supply Order & Fiscal Clearance", "FIN-2026-510", 6, "Finance & Budget", "Purchasing Agent", "Mathematics Department", "Clearance and fund encumbrance for annual printer supplies, paper stock, and computing peripherals.", "purchase order, fiscal clearance, supplies, encumbrance, budget"),
]


def seed():
    env = os.environ.get('FLASK_ENV', 'development')
    app = create_app(env)

    with app.app_context():
        print(f"Connecting to database: {app.config['SQLALCHEMY_DATABASE_URI']}")
        db.create_all()

        # Migration: add missing columns to the users table
        inspector = inspect(db.engine)
        cols = [c['name'] for c in inspector.get_columns('users')]
        if 'profile_image' not in cols:
            db.session.execute(text('ALTER TABLE users ADD COLUMN profile_image VARCHAR(255)'))
            print("Added profile_image column to users table.")
        if 'reset_token' not in cols:
            db.session.execute(text('ALTER TABLE users ADD COLUMN reset_token VARCHAR(255)'))
            print("Added reset_token column to users table.")
        if 'reset_token_expiry' not in cols:
            db.session.execute(text('ALTER TABLE users ADD COLUMN reset_token_expiry DATETIME'))
            print("Added reset_token_expiry column to users table.")
        db.session.commit()

        # Migration: add assigned_user_id column to the documents table
        doc_cols = [c['name'] for c in inspector.get_columns('documents')]
        if 'assigned_user_id' not in doc_cols:
            db.session.execute(text('ALTER TABLE documents ADD COLUMN assigned_user_id INT NULL'))
            print("Added assigned_user_id column to documents table.")

        # 1. Seed categories
        print("Seeding categories...")
        for cat_id, name, name_ar in CATEGORIES:
            cat = db.session.get(Category, cat_id)
            if not cat:
                cat = Category(id=cat_id, name=name, name_ar=name_ar)
                db.session.add(cat)
            else:
                cat.name = name
                cat.name_ar = name_ar
        db.session.commit()
        print(f"✓ Seeded {len(CATEGORIES)} categories.")

        # 2. Seed users
        print("Seeding users...")
        user_objs = {}
        for u_data in USERS:
            user = User.query.filter_by(username=u_data['username']).first()
            if not user:
                user = User(
                    full_name=u_data['full_name'],
                    username=u_data['username'],
                    email=u_data['email'],
                    role=u_data['role'],
                    department=u_data['department'],
                    status=u_data['status'],
                    is_active=True,
                )
                user.set_password(u_data['password'])
                db.session.add(user)
                db.session.flush()
                print(f"  + Created user: {u_data['username']} ({u_data['role']})")
            else:
                user.full_name = u_data['full_name']
                user.email = u_data['email']
                user.role = u_data['role']
                user.department = u_data['department']
                user.status = u_data['status']
                user.is_active = True
                user.set_password(u_data['password'])
                print(f"  • Updated user: {u_data['username']} ({u_data['role']})")
            user_objs[user.username] = user

        db.session.commit()
        admin_user = user_objs.get('admin') or user_objs.get('3bod')

        # 3. Seed Realistic Documents (50 total)
        print(f"Seeding {len(SEED_DOCUMENTS_DATA)} realistic documents...")
        existing_doc_count = Document.query.count()
        if existing_doc_count < 40:
            statuses = ['Approved', 'Approved', 'Approved', 'Under Review', 'Pending', 'Rejected']
            base_date = datetime.now() - timedelta(days=90)

            for idx, item in enumerate(SEED_DOCUMENTS_DATA):
                title, doc_num, cat_id, dept, sender, recipient, subject, keywords = item
                dept = DEFAULT_DEPARTMENT
                status = statuses[idx % len(statuses)]
                doc_date = (base_date + timedelta(days=idx * 1.8)).date()
                confidence = round(random.uniform(0.92, 0.99), 4)

                # Simulated extracted full text
                extracted_text = (
                    f"UNIVERSITY OF HIGHER ADMINISTRATIVE EXCELLENCE\n"
                    f"Official Document Number: {doc_num}\n"
                    f"Date of Issuance: {doc_date.strftime('%B %d, %Y')}\n"
                    f"Department / Unit: {dept}\n"
                    f"Issuer / From: {sender}\n"
                    f"Addressee / To: {recipient}\n"
                    f"Subject: {subject}\n\n"
                    f"This document represents certified administrative record {doc_num} pertaining to institutional "
                    f"governance, authorized procedures, and academic standards. {subject} "
                    f"All university personnel and departmental bodies are requested to note these records. "
                    f"Keywords: {keywords}.\n\n"
                    f"Certified by: {sender}\n"
                    f"Department of {dept}"
                )

                # Check if document with same number exists
                doc = Document.query.filter_by(document_number=doc_num).first()
                if not doc:
                    doc = Document(
                        title=title,
                        document_number=doc_num,
                        document_date=doc_date,
                        category_id=cat_id,
                        department=dept,
                        file_path=os.path.join(app.config['UPLOAD_FOLDER'], f"{doc_num}.pdf"),
                        uploader_id=admin_user.id if admin_user else 1,
                        status=status,
                        extracted_text=extracted_text,
                        keywords=keywords,
                        sender=sender,
                        recipient=recipient,
                        subject=subject,
                        confidence_score=confidence,
                    )
                    db.session.add(doc)
                    db.session.flush()

                    # Create Workflow Entry
                    wf = WorkflowEntry(
                        document_id=doc.id,
                        assigned_user_id=admin_user.id if admin_user else 1,
                        status=status,
                        notes=f"Initial processing. Automated AI categorization score: {int(confidence*100)}%."
                    )
                    db.session.add(wf)

                    # Create Document History logs
                    h1 = DocumentHistory(
                        document_id=doc.id,
                        action='uploaded',
                        user_id=admin_user.id if admin_user else 1,
                        details=f"Uploaded document {doc_num}. PyMuPDF extracted text ({len(extracted_text)} chars)."
                    )
                    h2 = DocumentHistory(
                        document_id=doc.id,
                        action='verified',
                        user_id=admin_user.id if admin_user else 1,
                        details=f"Verified metadata: Category {CATEGORIES[cat_id-1][1]}, Dept: {dept}."
                    )
                    db.session.add_all([h1, h2])

                    if status in ('Approved', 'Rejected'):
                        h3 = DocumentHistory(
                            document_id=doc.id,
                            action='approved' if status == 'Approved' else 'rejected',
                            user_id=admin_user.id if admin_user else 1,
                            details=f"Workflow completed: Document was {status.lower()} by administrator."
                        )
                        db.session.add(h3)

            db.session.commit()
            print(f"✓ Seeded {len(SEED_DOCUMENTS_DATA)} realistic university documents with workflow logs!")
        else:
            print(f"✓ Database already contains {existing_doc_count} documents. Skipping document generation.")

        # 4. Seed sample Generated Documents if needed
        gen_count = GeneratedDocument.query.count()
        if gen_count < 3:
            gen_docs = [
                GeneratedDocument(
                    title="Formal Notice of Academic Council Meeting",
                    template_type="official_letter",
                    content_json='{"subject": "Academic Council Regular Session", "recipient_name": "All College Deans", "body": "You are cordially invited to attend the upcoming academic council session to discuss curriculum advancements."}',
                    file_path=os.path.join(app.config['UPLOAD_FOLDER'], "generated_official_letter_01.pdf"),
                    creator_id=admin_user.id if admin_user else 1,
                    status="Approved",
                ),
                GeneratedDocument(
                    title="Procurement Requisition for Library Computing Peripherals",
                    template_type="admin_request",
                    content_json='{"request_type": "Hardware Purchase", "requester_name": "Chief Librarian", "details": "Requisition of 15 high-throughput barcode scanners and 20 document terminals for the campus library."}',
                    file_path=os.path.join(app.config['UPLOAD_FOLDER'], "generated_admin_request_02.pdf"),
                    creator_id=admin_user.id if admin_user else 1,
                    status="Approved",
                ),
                GeneratedDocument(
                    title="Minutes of Departmental Research Symposium Session",
                    template_type="meeting_minutes",
                    content_json='{"meeting_title": "Research Excellence Symposium", "chairperson": "Vice Chancellor of Research", "agenda": "1. Review of annual research awards\\n2. Grant allocations for 2026"}',
                    file_path=os.path.join(app.config['UPLOAD_FOLDER'], "generated_meeting_minutes_03.pdf"),
                    creator_id=admin_user.id if admin_user else 1,
                    status="Approved",
                ),
            ]
            db.session.add_all(gen_docs)
            db.session.commit()
            print("✓ Seeded sample generated documents.")

        print("\n=======================================================")
        print("SEEDING COMPLETED SUCCESSFULLY")
        print(f"Total Users:      {User.query.count()}")
        print(f"Total Documents:  {Document.query.count()}")
        print(f"  - Approved:     {Document.query.filter_by(status='Approved').count()}")
        print(f"  - Pending:      {Document.query.filter_by(status='Pending').count()}")
        print(f"  - Under Review: {Document.query.filter_by(status='Under Review').count()}")
        print(f"  - Rejected:     {Document.query.filter_by(status='Rejected').count()}")
        print(f"Generated Docs:   {GeneratedDocument.query.count()}")
        print("=======================================================\n")


if __name__ == '__main__':
    seed()
