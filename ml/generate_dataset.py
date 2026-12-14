"""
generate_dataset.py
-------------------
Generates ~400 synthetic labeled English documents (≈67 per category) for 6 categories
commonly found in a university document management system.

Categories:
  0 - Official Correspondence
  1 - Administrative Requests
  2 - Meeting Minutes
  3 - Academic Documents
  4 - Human Resources Documents
  5 - Financial Documents

Outputs:
  data/dataset/doc_{id}.txt  - individual document text files
  data/labels.csv            - CSV with columns: filename, category, category_id
"""

import os
import random
import csv
from pathlib import Path

# ─────────────────────── Seed for reproducibility ────────────────────────────
random.seed(42)

# ─────────────────────────── Shared Names / Places ───────────────────────────
FIRST_NAMES = [
    "Ahmad", "Sara", "Khalid", "Layla", "Omar", "Fatima", "Hassan", "Nour",
    "Yousef", "Reem", "Abdullah", "Hana", "Tariq", "Dina", "Bilal", "Maha",
    "Faris", "Sana", "Zaid", "Lina", "Majed", "Rana", "Samir", "Huda",
    "Wael", "Amira", "Nasser", "Ruba", "Jamal", "Yasmin"
]
LAST_NAMES = [
    "Al-Rashidi", "Al-Mansouri", "Al-Hamdan", "Al-Otaibi", "Al-Zahrani",
    "Al-Shehri", "Al-Ghamdi", "Al-Qahtani", "Al-Harbi", "Al-Dosari",
    "Al-Mutairi", "Al-Enezi", "Al-Subaie", "Al-Anazi", "Al-Khalidi"
]

DEPARTMENTS = [
    "Department of Computer Science",
    "Faculty of Engineering",
    "College of Business Administration",
    "Department of Mathematics",
    "Faculty of Medicine",
    "Department of Physics",
    "College of Arts and Humanities",
    "Department of Chemistry",
    "Faculty of Law",
    "Department of Architecture",
    "College of Education",
    "Department of Biology",
    "Faculty of Pharmacy",
    "Department of Economics",
    "College of Information Technology"
]

UNIVERSITY = "Al-Rashid University"
CITIES = ["Riyadh", "Jeddah", "Dammam", "Mecca", "Medina", "Khobar", "Tabuk", "Abha"]

def rand_name():
    return f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"

def rand_dept():
    return random.choice(DEPARTMENTS)

def rand_city():
    return random.choice(CITIES)

def rand_date():
    year = random.choice([2023, 2024, 2025])
    month = random.randint(1, 12)
    day = random.randint(1, 28)
    formats = [
        f"{day:02d}/{month:02d}/{year}",
        f"{year}-{month:02d}-{day:02d}",
        f"{day} {['January','February','March','April','May','June','July','August','September','October','November','December'][month-1]} {year}",
    ]
    return random.choice(formats)

def rand_doc_number(prefix="DOC"):
    return f"{prefix}-{random.randint(100, 999)}/{random.randint(2023, 2025)}"

def rand_amount():
    return f"${random.randint(500, 150000):,}.{random.randint(0,99):02d}"

def rand_gpa():
    return f"{random.uniform(2.0, 4.0):.2f}"

def rand_course():
    codes = ["CS", "MATH", "ENG", "BUS", "PHYS", "CHEM", "BIO", "ARCH", "LAW", "ECON"]
    return f"{random.choice(codes)}{random.randint(100,499)}"

# ══════════════════════════════════════════════════════════════════════════════
# CATEGORY 0: Official Correspondence
# ══════════════════════════════════════════════════════════════════════════════

def generate_official_correspondence():
    sender = rand_name()
    recipient = rand_name()
    dept_from = rand_dept()
    dept_to = rand_dept()
    date = rand_date()
    doc_no = rand_doc_number("ORD")
    city = rand_city()
    subject = random.choice([
        "Cooperation Agreement Between Departments",
        "Official Notification Regarding Policy Update",
        "Formal Request for Information Exchange",
        "Inter-Departmental Coordination Notice",
        "Announcement of Academic Calendar Changes",
        "Formal Invitation to Annual Conference",
        "Notice of Administrative Restructuring",
        "Official Memorandum on Resource Allocation",
    ])

    openings = [
        f"We hereby write to formally notify your esteemed department of the following matter.",
        f"This letter serves as official correspondence from the {dept_from} to the {dept_to}.",
        f"On behalf of {UNIVERSITY}, we address this communiqué to the attention of the relevant authorities.",
        f"In accordance with university protocols, this formal letter is directed to your office.",
        f"Please accept this communication as official notification from the undersigned department.",
        f"This document constitutes a formal letter issued by the administration of {dept_from}.",
        f"We write with due respect and in adherence to institutional correspondence guidelines.",
        f"The following represents an official communication issued under the authority of {UNIVERSITY}.",
        f"It is with great respect that we issue this formal correspondence to your distinguished office.",
        f"This letter is issued in compliance with the university's administrative communication standards.",
    ]

    bodies = [
        f"The subject matter pertains to {subject.lower()}. We wish to underscore the importance of maintaining clear and transparent communication channels between the two departments involved. All parties are encouraged to adhere to the agreed-upon procedures and to escalate any concerns through the proper institutional channels.",
        f"As previously discussed in our joint meeting, it has become necessary to formalize the arrangement concerning {subject.lower()}. The {dept_from} requests that the {dept_to} furnish the required documentation by the specified deadline to avoid administrative delays.",
        f"The university administration has mandated that all departments review their current procedures in light of recent policy amendments. This letter specifically addresses the responsibilities of your department with regard to {subject.lower()}. Full compliance is expected by {date}.",
        f"In reference to the earlier memorandum circulated on {date}, we wish to reiterate the significance of the matter at hand. The cooperation between {dept_from} and {dept_to} is integral to the smooth functioning of university operations, and this letter formalizes the expectations moving forward.",
        f"Following consultations with the university president's office, we have been authorized to issue this notice regarding {subject.lower()}. The directive applies to all faculty and administrative staff within the relevant departments, and implementation should commence immediately upon receipt of this letter.",
        f"It has come to our attention that certain procedural inconsistencies exist within the current framework. This correspondence seeks to clarify the official position of {UNIVERSITY} and to provide guidance on the corrective measures to be adopted by all concerned parties.",
        f"The purpose of this letter is to formally acknowledge the contribution of the {dept_to} in the recent collaborative effort and to outline the next steps in the ongoing partnership. We commend the professionalism displayed and look forward to continued institutional cooperation.",
        f"As per the directives issued by the Academic Council on {date}, all departments are obligated to review and update their administrative records. This letter serves as a formal reminder and provides specific instructions applicable to the {dept_to}.",
    ]

    closings = [
        f"We trust this matter will receive your prompt attention. Please do not hesitate to contact us should further clarification be required.\n\nYours sincerely,\n{sender}\n{dept_from}\n{UNIVERSITY}",
        f"We look forward to your cooperation in this regard. This letter is issued under Document No. {doc_no}.\n\nRespectfully,\n{sender}\nDirector, {dept_from}",
        f"Please acknowledge receipt of this correspondence at your earliest convenience.\n\nWith regards,\n{sender}\nAdministrative Affairs, {UNIVERSITY}",
        f"The undersigned remains available for any further discussion on the above matter.\n\nSincerely,\n{sender}\n{dept_from}, {city}",
        f"This communication is classified as official and should be filed accordingly in your departmental records.\n\nFormally submitted,\n{sender}\n{dept_from}",
    ]

    addl = [
        f"\nDocument Reference: {doc_no}\nDate of Issue: {date}\nTo: {recipient}, {dept_to}",
        f"\nCC: Office of the Registrar\nCC: Vice President for Academic Affairs\nDate: {date}",
        f"\nThis letter supersedes all previous informal communications on the subject.\nIssued in {city} on {date}.",
    ]

    body = random.choice(openings) + "\n\n" + random.choice(bodies)
    if random.random() > 0.4:
        body += "\n\n" + random.choice(bodies)
    body += "\n\n" + random.choice(closings) + random.choice(addl)
    return f"Subject: {subject}\n\n" + body


# ══════════════════════════════════════════════════════════════════════════════
# CATEGORY 1: Administrative Requests
# ══════════════════════════════════════════════════════════════════════════════

def generate_administrative_request():
    requester = rand_name()
    dept = rand_dept()
    date = rand_date()
    doc_no = rand_doc_number("ADM")

    request_types = [
        ("leave", "annual leave", "vacation entitlement"),
        ("equipment", "procurement of office equipment", "new hardware"),
        ("room booking", "reservation of conference room", "facility use"),
        ("budget reallocation", "reallocation of departmental budget", "funding"),
        ("staff addition", "hiring additional support staff", "personnel"),
        ("access permission", "system access permissions", "IT access"),
        ("travel authorization", "official travel approval", "business trip"),
        ("maintenance", "facility maintenance request", "repair services"),
    ]
    req_type, req_desc, req_short = random.choice(request_types)
    duration = f"{random.randint(1, 30)} days"
    start = rand_date()

    openings = [
        f"I, {requester}, a faculty member of the {dept}, respectfully submit this request for {req_desc}.",
        f"This application is submitted by {requester} from the {dept} regarding {req_desc}.",
        f"On behalf of the {dept}, I am formally requesting approval for {req_desc} from the relevant authority.",
        f"I would like to bring to your attention my requirement for {req_desc} as detailed in this request.",
        f"This formal request is submitted to the Dean's office concerning the matter of {req_desc}.",
        f"Please find below a formal application submitted by {requester} of {dept} for {req_desc}.",
        f"I am writing to formally apply for {req_desc} in accordance with university administrative procedures.",
        f"This document represents an official application for {req_short} submitted to {UNIVERSITY} management.",
        f"The undersigned hereby applies for {req_desc} and provides the necessary justification herewith.",
        f"In compliance with institutional request procedures, I submit this application for {req_desc}.",
    ]

    bodies = [
        f"The reason for this request is to ensure the continued smooth operation of departmental activities. The {req_short} is essential for meeting our upcoming obligations and project deadlines. All required supporting documents have been attached for your review.",
        f"The proposed period for this request is from {start} for a duration of {duration}. During this time, the responsibilities will be delegated to a designated colleague to ensure continuity. Prior approval has been obtained from the immediate supervisor.",
        f"This request is made in light of increased workload and operational demands within the {dept}. The approval of this request would directly contribute to improving departmental efficiency and staff well-being. We appreciate the administration's consideration of this matter.",
        f"All necessary prerequisites have been met as per the university's administrative handbook, section pertaining to {req_type}. Approval is sought by {date} to allow sufficient time for preparation and implementation. The requester agrees to adhere to all conditions stipulated in the approval notice.",
        f"I have discussed this request with my department head, who has expressed support for this application. The urgency of this matter is due to operational constraints that have arisen recently. Kindly expedite the approval process at your earliest convenience.",
        f"This application has been reviewed and endorsed at the departmental level. The attached documentation provides full justification for the request and outlines the expected benefits to the {dept}. We request a formal decision by {date}.",
        f"The request is in line with the university's strategic plan for the current academic year. Resources required are within the approved budgetary limits for the {dept}. Implementation will commence immediately upon receiving written approval.",
        f"To avoid disruption to academic and administrative schedules, it is requested that this application be prioritized. The {dept} is committed to fulfilling all obligations while the requested {req_type} is in effect. Full compliance with university policies will be maintained throughout.",
    ]

    closings = [
        f"I kindly request your approval at the earliest opportunity.\n\nRespectfully submitted,\n{requester}\n{dept}\n{UNIVERSITY}\nDate: {date}\nRef: {doc_no}",
        f"Your favorable consideration of this request will be greatly appreciated.\n\nSincerely,\n{requester}\n{dept}\nDate: {date}",
        f"I trust this request meets the necessary criteria and look forward to a positive response.\n\nYours truly,\n{requester}\n{dept}, {UNIVERSITY}",
        f"Please process this request as soon as possible. Attached: supporting documents.\n\nSubmitted by:\n{requester}\nRef No: {doc_no}",
        f"Thank you for your time and consideration in reviewing this application.\n\nWith regards,\n{requester}\n{dept}",
    ]

    body = random.choice(openings) + "\n\n" + random.choice(bodies)
    if random.random() > 0.3:
        body += "\n\n" + random.choice(bodies)
    body += "\n\n" + random.choice(closings)
    return f"Application for: {req_desc.title()}\nDocument No: {doc_no}\n\n" + body


# ══════════════════════════════════════════════════════════════════════════════
# CATEGORY 2: Meeting Minutes
# ══════════════════════════════════════════════════════════════════════════════

def generate_meeting_minutes():
    date = rand_date()
    dept = rand_dept()
    chair = rand_name()
    secretary = rand_name()
    n_attendees = random.randint(4, 10)
    attendees = [rand_name() for _ in range(n_attendees)]
    meeting_no = f"MOM-{random.randint(1,50):02d}/{random.randint(2023,2025)}"
    location = random.choice(["Conference Room A", "Main Hall", "Seminar Room 3", "Board Room", "Dean's Office Conference Room", "Room 204, Admin Building"])
    start_time = f"{random.randint(8,11)}:{'00' if random.random()>0.5 else '30'} AM"

    agenda_items = [
        "Review of previous meeting action items",
        "Budget allocation for the upcoming semester",
        "Academic calendar revisions",
        "Research grant applications update",
        "Student enrollment statistics",
        "Faculty performance review criteria",
        "Laboratory equipment procurement",
        "Curriculum revision proposals",
        "Staff training and development programs",
        "Departmental KPI assessment",
        "Internship program partnerships",
        "Library resource expansion",
        "International collaboration agreements",
        "Student welfare and support services",
    ]
    chosen_agenda = random.sample(agenda_items, random.randint(3, 6))

    decisions = [
        "It was unanimously decided to proceed with the proposed changes effective the next academic term.",
        "The committee resolved to form a sub-committee to investigate the matter further and report back within two weeks.",
        "Approval was granted for the budget request subject to availability of funds from the central treasury.",
        "The meeting agreed to table the discussion on curriculum revision until the next session pending additional data.",
        "Members voted in favor of the new policy with amendments to be incorporated before implementation.",
        "The chair directed that all action items be completed before the specified deadlines and reported via email.",
        "It was agreed that additional stakeholder consultation is required before a final decision can be made.",
        "The proposal was approved in principle, with a detailed implementation plan to be submitted within 30 days.",
    ]

    action_items = [
        f"{rand_name()} – Submit revised budget report by {rand_date()}.",
        f"{rand_name()} – Coordinate with IT department for system access by {rand_date()}.",
        f"{rand_name()} – Prepare draft policy document and circulate for review.",
        f"{rand_name()} – Follow up with external partners regarding MOU signing.",
        f"{rand_name()} – Compile student performance data for next meeting.",
        f"All department heads – Ensure compliance with the new administrative directives.",
        f"{rand_name()} – Contact procurement office regarding pending equipment orders.",
    ]

    absentees_text = ""
    if random.random() > 0.5:
        absentees = [rand_name() for _ in range(random.randint(1, 3))]
        absentees_text = f"\nApologies Received From: {', '.join(absentees)}"

    text = f"""MINUTES OF MEETING
Meeting Reference: {meeting_no}
Department/Committee: {dept}
Date: {date}
Time: {start_time}
Venue: {location}

Chairperson: {chair}
Secretary/Recorder: {secretary}
Quorum Status: Quorum was {'achieved' if n_attendees >= 4 else 'noted as borderline'}
{absentees_text}

ATTENDEES:
{chr(10).join(f'  {i+1}. {a}' for i, a in enumerate(attendees))}

AGENDA ITEMS:
{chr(10).join(f'  {i+1}. {item}' for i, item in enumerate(chosen_agenda))}

PROCEEDINGS:

The meeting was called to order by {chair} at {start_time}. A quorum was confirmed and the agenda was adopted without amendments.

"""

    for i, item in enumerate(chosen_agenda):
        disc = random.choice([
            f"The committee discussed {item.lower()} in detail. Several perspectives were presented by members.",
            f"An extensive discussion on {item.lower()} took place. Members raised concerns and suggestions were noted.",
            f"The chairperson introduced the topic of {item.lower()} and invited input from all present.",
            f"Following a brief presentation, the floor was opened for debate on {item.lower()}.",
        ])
        decision = random.choice(decisions)
        text += f"{i+1}. {item.upper()}\n   {disc} {decision}\n\n"

    text += f"""DECISIONS SUMMARY:
The meeting formally approved the agenda items as discussed above. Minutes will be circulated within 5 working days.

ACTION ITEMS:
{chr(10).join(f'  • {ai}' for ai in random.sample(action_items, min(len(action_items), random.randint(2,4))))}

NEXT MEETING:
The next meeting is scheduled for {rand_date()} at {location}.

The meeting was adjourned at {random.randint(10,13)}:{random.choice(['00','15','30','45'])} {'AM' if random.randint(10,13)<12 else 'PM'}.

Recorded by: {secretary}
Approved by: {chair} (Chairperson)
"""
    return text


# ══════════════════════════════════════════════════════════════════════════════
# CATEGORY 3: Academic Documents
# ══════════════════════════════════════════════════════════════════════════════

def generate_academic_document():
    student = rand_name()
    student_id = f"U{random.randint(100000, 999999)}"
    dept = rand_dept()
    date = rand_date()
    doc_no = rand_doc_number("ACD")
    gpa = rand_gpa()
    academic_year = random.choice(["2022/2023", "2023/2024", "2024/2025"])
    semester = random.choice(["First Semester", "Second Semester", "Summer Session"])
    level = random.choice(["Freshman", "Sophomore", "Junior", "Senior", "Graduate"])
    degree = random.choice(["Bachelor of Science", "Bachelor of Arts", "Master of Science", "Doctor of Philosophy", "Bachelor of Engineering"])

    doc_subtypes = [
        "academic_transcript",
        "enrollment_certificate",
        "degree_audit",
        "course_completion_letter",
        "academic_probation_notice",
        "honor_roll_certificate",
        "recommendation_letter",
        "graduation_project_plan",
        "capstone_proposal",
        "thesis_outline",
        "course_syllabus",
    ]
    subtype = random.choice(doc_subtypes)

    courses = [(rand_course(), random.choice(["A", "B+", "B", "C+", "C", "D", "F"]), random.randint(1, 4)) for _ in range(random.randint(4, 7))]

    if subtype == "academic_transcript":
        text = f"""OFFICIAL ACADEMIC TRANSCRIPT
{UNIVERSITY}
Office of the Registrar

Document No: {doc_no}
Date of Issue: {date}

Student Name:    {student}
Student ID:      {student_id}
Program:         {degree} – {dept}
Level:           {level}
Academic Year:   {academic_year}, {semester}
Cumulative GPA:  {gpa} / 4.00

COURSE RECORD:
{'─'*55}
{'Course Code':<12} {'Course Name':<30} {'Grade':<6} {'Credits'}
{'─'*55}
"""
        for code, grade, credits in courses:
            text += f"{code:<12} {'Selected Topics in ' + code:<30} {grade:<6} {credits}\n"
        total_credits = sum(c[2] for c in courses)
        text += f"{'─'*55}\nTotal Credits Earned: {total_credits}\n\n"
        text += f"""ACADEMIC STANDING: {'Good Standing' if float(gpa) >= 2.0 else 'Probation'}

This transcript is an official document issued by the Office of the Registrar at {UNIVERSITY}. 
Any alteration renders this document invalid. Issued in {rand_city()} on {date}.

Registrar's Signature: _________________
Official Seal: [STAMP]
"""

    elif subtype == "enrollment_certificate":
        text = f"""CERTIFICATE OF ENROLLMENT
{UNIVERSITY}
Office of the Registrar

Reference No: {doc_no}
Date: {date}

TO WHOM IT MAY CONCERN:

This is to certify that {student} (Student ID: {student_id}) is currently enrolled as a {level} student 
in the {dept} at {UNIVERSITY}.

The student is pursuing the degree of {degree} and is registered for the {semester} of the academic 
year {academic_year}.

Current enrollment status: Full-Time
Cumulative GPA: {gpa} / 4.00
Expected Graduation: {random.choice(['May', 'December'])} {random.randint(2025,2028)}

This certificate is issued upon the student's request for official purposes such as scholarship 
applications, visa processing, or banking requirements.

{UNIVERSITY} confirms that the information stated herein is accurate as of the date of issuance.

Issued by:
Office of the Registrar
{UNIVERSITY}
Date: {date}
"""

    elif subtype == "honor_roll_certificate":
        text = f"""CERTIFICATE OF ACADEMIC EXCELLENCE
{UNIVERSITY}

This certificate is proudly presented to

    {student}
    Student ID: {student_id}

in recognition of outstanding academic achievement during the {semester} of {academic_year}.

The student has been placed on the Dean's Honor Roll for maintaining a semester GPA of {gpa} / 4.00,
which meets the criteria for distinguished academic performance in the {dept}.

Award Type: Dean's List
Academic Period: {academic_year} – {semester}
Department: {dept}
Degree Program: {degree}

Awarded on {date} by the academic leadership of {UNIVERSITY}.

Dean of {dept}: ___________________
Registrar: ___________________________
"""

    elif subtype == "course_completion_letter":
        text = f"""COURSE COMPLETION CONFIRMATION
{UNIVERSITY}
Department: {dept}

Document Ref: {doc_no}
Date: {date}

This letter confirms that {student} (Student ID: {student_id}), enrolled in the {degree} program 
at {UNIVERSITY}, has successfully completed the following course(s) during {academic_year}:

"""
        for code, grade, credits in courses[:3]:
            text += f"  - {code}: Grade {grade}, {credits} credit hours\n"
        text += f"""
Total credit hours completed this period: {sum(c[2] for c in courses[:3])}
Overall academic performance: {'Satisfactory' if float(gpa) >= 2.0 else 'Below expectations'}

This document serves as official confirmation of course completion and may be submitted to 
relevant institutions as proof of academic progress.

Prepared by: {rand_name()}, Academic Affairs Coordinator
{dept}, {UNIVERSITY}
Date: {date}
"""

    elif subtype == "graduation_project_plan":
        supervisor = rand_name()
        project_titles = [
            "AI-Based Intelligent Administrative Document Automation System for Universities",
            "Autonomous Campus Navigation and Mobile Robotic Mapping Framework",
            "Smart University Portal with Machine Learning Administrative Workflows",
            "Deep Learning Based Medical Image Classification and Clinical Decision Support",
            "Distributed Blockchain Architecture for Academic Credential Verification",
            "Cybersecurity Intrusion Detection and Automated Log Analysis Platform",
            "Natural Language Processing for Institutional Archive and Document Management"
        ]
        proj_title = random.choice(project_titles)
        text = f"""GRADUATION PROJECT PLAN & SENIOR CAPSTONE SPECIFICATION
{UNIVERSITY}
{dept}
Academic Term: {semester}, Academic Year {academic_year}

Project Document Reference: {doc_no}
Date of Submission: {date}

PROJECT TITLE:
{proj_title}

STUDENT INVESTIGATORS & CANDIDATES:
Lead Student: {student} (Student ID: {student_id})
Degree Program: {degree}
Academic Standing: Final Year Senior Undergraduate
Faculty Supervisor / Advisor: Dr. {supervisor}

1. ACADEMIC OBJECTIVES & PROJECT SCOPE
This graduation project plan establishes the academic scope, system architecture, database modeling, 
and machine learning pipeline implementation for {proj_title}. The work fulfills final capstone graduation 
requirements in the {dept} as certified by the faculty academic curriculum committee.

2. METHODOLOGY & TECHNICAL DELIVERABLES
- Comprehensive literature review on intelligent automation and classification models.
- Machine learning pipeline development: text preprocessing, TF-IDF feature extraction, and SVM classifiers.
- Full-stack web application development adhering to university role-based access control and security protocols.
- Evaluation metrics: accuracy, precision, recall, confusion matrix, and system response time benchmarks.
- Oral defense before the department academic examination panel and final thesis submission.

3. SEMESTER MILESTONES & WORK PLAN
- Weeks 1-4: Proposal approval, literature survey, and academic requirements engineering.
- Weeks 5-8: Dataset preparation, algorithm prototyping, and mid-term evaluation review.
- Weeks 9-12: Full system deployment, testing, and documentation of results.
- Weeks 13-15: Final capstone defense and submission of graduation project thesis.

Academic Supervisor Approval:
Dr. {supervisor}, Department of {dept}
Signature: ___________________________
Dean of Academic Affairs Approval: ___________________________
Date: {date}
"""

    elif subtype == "capstone_proposal":
        supervisor = rand_name()
        text = f"""SENIOR DESIGN CAPSTONE PROJECT PROPOSAL
{UNIVERSITY}
Faculty of Engineering & Information Technology
Department: {dept}

Document Ref: {doc_no}
Submission Date: {date}

Student Investigator: {student} (ID: {student_id})
Academic Degree: {degree}
Academic Advisor: Prof. {supervisor}

Project Title:
Intelligent Document Extraction and Natural Language Processing for University Administration

Abstract:
This academic capstone proposal establishes the technical and experimental objectives for 
the senior engineering design project. Under academic supervision, the candidate will design 
an end-to-end software platform incorporating document intelligence, optical character recognition, 
and machine learning classification algorithms.

Evaluation & Academic Grading Criteria:
- Problem definition and technical feasibility: 25%
- Software design, database architecture, and implementation: 35%
- Experimental evaluation, precision-recall analysis, and validation: 20%
- Final project documentation, presentation, and academic defense: 20%

Certified by Academic Examination Committee:
Faculty Advisor: Prof. {supervisor}
Department Chair: {rand_name()}
Date: {date}
"""

    elif subtype == "thesis_outline":
        supervisor = rand_name()
        text = f"""MASTER THESIS / DISSERTATION PROPOSAL OUTLINE
{UNIVERSITY}
School of Graduate Studies
Department: {dept}

Document ID: {doc_no}
Date: {date}

Candidate: {student} (Student ID: {student_id})
Degree Track: {degree}
Principal Supervisor: Dr. {supervisor}

Thesis Topic:
Machine Learning Approaches for University Administrative Document Automation and Classification.

Research Hypotheses & Academic Framework:
The thesis investigates comparative classification performance between Naive Bayes, Linear Support 
Vector Classifiers, and contextual embeddings across academic and administrative document corpora. 
The study addresses class imbalance, multilingual Arabic-English OCR pipelines, and real-time processing.

Defense Timeline & Academic Milestones:
- Comprehensive Examination: Passed
- Research Proposal Defense: Approved by Academic Committee
- Final Dissertation Submission and Oral Defense: Scheduled for {semester} {academic_year}

Approved:
Graduate Studies Committee: ___________________________
Research Supervisor: Dr. {supervisor}
Date: {date}
"""

    elif subtype == "course_syllabus":
        instructor = rand_name()
        text = f"""COURSE SYLLABUS & ACADEMIC CURRICULUM SPECIFICATION
{UNIVERSITY}
{dept}
Semester: {semester} {academic_year}

Course Code: {rand_course()}
Course Title: Machine Learning Engineering & Intelligent Software Systems
Credit Hours: 3 Credit Hours
Instructor: Dr. {instructor}
Office Hours: Sunday & Tuesday 10:00 - 12:00

Course Overview & Learning Objectives:
This undergraduate academic course provides students with fundamental concepts in artificial 
intelligence, text classification, feature extraction, and full-stack software development. 
Students undertake a semester-long graduation-level project covering end-to-end design.

Grading & Examination Structure:
- Midterm Academic Exam: 25%
- Laboratory Projects & Homework: 25%
- Capstone Term Project: 25%
- Final Comprehensive Examination: 25%

Academic Honesty Policy:
Students must adhere strictly to academic integrity standards of {UNIVERSITY}.
"""

    else:  # academic_probation_notice or recommendation_letter or degree_audit
        writer = rand_name()
        text = f"""ACADEMIC NOTICE / ADVISORY LETTER
{UNIVERSITY}
Department: {dept}

Reference: {doc_no}
Date: {date}

To: {student}
Student ID: {student_id}
Program: {degree}

Dear {student.split()[0]},

This letter is to inform you regarding your academic standing at {UNIVERSITY} as of {date}.

Your current cumulative GPA stands at {gpa} / 4.00. {'This places you in good academic standing.' if float(gpa) >= 2.5 else 'You are hereby advised to seek academic counseling and improve your performance urgently.'}

As a {level} student in {semester} of {academic_year}, you are expected to maintain a minimum GPA 
of 2.00 to remain in good standing. {'You have met this requirement.' if float(gpa) >= 2.0 else 'Failure to meet this threshold by the next semester may result in academic suspension.'}

The university offers a range of academic support services including tutoring centers, counseling, 
and peer mentorship programs. You are strongly encouraged to take advantage of these resources.

Please schedule an appointment with your academic advisor at your earliest convenience to discuss 
your academic plan for the upcoming {semester}.

Sincerely,
{writer}
Academic Affairs Office
{dept}, {UNIVERSITY}
Date: {date}
"""

    return text


# ══════════════════════════════════════════════════════════════════════════════
# CATEGORY 4: Human Resources Documents
# ══════════════════════════════════════════════════════════════════════════════

def generate_hr_document():
    employee = rand_name()
    emp_id = f"EMP-{random.randint(1000, 9999)}"
    dept = rand_dept()
    date = rand_date()
    doc_no = rand_doc_number("HR")
    position = random.choice([
        "Associate Professor", "Assistant Professor", "Lecturer", "Lab Instructor",
        "Administrative Officer", "Department Coordinator", "Research Assistant",
        "IT Support Specialist", "Library Manager", "Finance Officer"
    ])
    salary = f"${random.randint(3000, 12000):,}"
    hr_manager = rand_name()

    hr_subtypes = [
        "employment_contract",
        "promotion_letter",
        "termination_notice",
        "performance_review",
        "leave_approval",
        "job_offer_letter",
        "disciplinary_notice",
    ]
    subtype = random.choice(hr_subtypes)

    if subtype == "employment_contract":
        start = rand_date()
        duration = random.choice(["one (1) year", "two (2) years", "three (3) years", "indefinite"])
        text = f"""EMPLOYMENT CONTRACT
{UNIVERSITY}
Human Resources Department

Contract No: {doc_no}
Date: {date}

This employment contract is entered into between {UNIVERSITY} (hereinafter "the University") 
and {employee} (hereinafter "the Employee"), Employee ID: {emp_id}.

TERMS OF EMPLOYMENT:

1. POSITION AND DEPARTMENT
   The Employee is hereby appointed to the position of {position} in the {dept}.

2. COMMENCEMENT AND DURATION
   Employment commences on {start} and is for a period of {duration}, subject to renewal 
   upon mutual agreement and satisfactory performance.

3. COMPENSATION
   The Employee will receive a monthly salary of {salary}, subject to applicable deductions 
   in accordance with university policy and prevailing regulations.

4. DUTIES AND RESPONSIBILITIES
   The Employee shall perform all duties associated with the role of {position}, including 
   but not limited to teaching, research, administration, and community engagement as determined 
   by the {dept} and university leadership.

5. WORKING HOURS
   Standard working hours are {random.randint(35,40)} hours per week. Overtime may be required 
   based on academic calendar and departmental needs.

6. LEAVE ENTITLEMENT
   The Employee is entitled to {random.randint(21,30)} days of annual leave, in addition to 
   sick leave and other statutory entitlements as per university HR policy.

7. CONFIDENTIALITY
   The Employee agrees to maintain the confidentiality of all university information and not 
   to disclose proprietary data to unauthorized parties.

8. TERMINATION
   Either party may terminate this contract with {random.randint(30,90)} days written notice. 
   The University reserves the right to terminate immediately in cases of gross misconduct.

This contract is governed by the regulations of {UNIVERSITY} and applicable labor laws.

Signed by:

Employee: ___________________          HR Manager: ___________________
{employee}                              {hr_manager}
Date: {date}                           Date: {date}
"""

    elif subtype == "promotion_letter":
        new_position = random.choice(["Associate Professor", "Full Professor", "Senior Lecturer", "Department Head", "Deputy Dean"])
        text = f"""LETTER OF PROMOTION
{UNIVERSITY}
Human Resources Department

Ref: {doc_no}
Date: {date}

To: {employee}
Employee ID: {emp_id}
Current Position: {position}
Department: {dept}

Dear {employee.split()[0]},

We are pleased to inform you that following a thorough review of your professional performance, 
academic contributions, and service to {UNIVERSITY}, the Human Resources Committee has approved 
your promotion to the position of {new_position}, effective {rand_date()}.

This decision reflects the university's recognition of your dedication, expertise, and 
significant contributions to the {dept}. Your new role carries additional responsibilities 
in line with the position grade.

REVISED COMPENSATION:
New Monthly Salary: ${random.randint(6000, 15000):,}
Applicable Benefits: As per the university's revised compensation structure for {new_position}

Please report to the HR Department to complete the necessary documentation. We congratulate you 
on this well-deserved achievement and look forward to your continued contributions.

Sincerely,
{hr_manager}
Director of Human Resources
{UNIVERSITY}
Date: {date}
"""

    elif subtype == "termination_notice":
        reason = random.choice([
            "end of contract term",
            "voluntary resignation",
            "organizational restructuring",
            "redundancy",
        ])
        text = f"""TERMINATION NOTICE
{UNIVERSITY}
Human Resources Department

Notice No: {doc_no}
Date: {date}

Employee Name: {employee}
Employee ID: {emp_id}
Position: {position}
Department: {dept}

Dear {employee.split()[0]},

This letter serves as formal notification that your employment with {UNIVERSITY} will conclude 
on {rand_date()} due to {reason}.

All final dues, including remaining salary, accrued leave encashment, and other entitlements, 
will be processed and disbursed within {random.randint(10,30)} working days of your last working day.

You are required to complete a formal handover of all university property, access cards, IT 
equipment, and official files to your immediate supervisor prior to your departure.

The university thanks you for your service to the {dept} and wishes you success in your 
future endeavors.

Yours sincerely,
{hr_manager}
HR Department, {UNIVERSITY}
"""

    elif subtype == "performance_review":
        rating = random.choice(["Excellent", "Very Good", "Good", "Satisfactory", "Needs Improvement"])
        score = random.randint(60, 100)
        text = f"""ANNUAL PERFORMANCE REVIEW
{UNIVERSITY}
Human Resources Department

Review Reference: {doc_no}
Review Period: {random.choice(['2023/2024', '2024/2025'])}
Date of Review: {date}

EMPLOYEE INFORMATION:
Name: {employee}
Employee ID: {emp_id}
Position: {position}
Department: {dept}
Supervisor: {rand_name()}

PERFORMANCE SUMMARY:

The annual performance review for {employee} has been conducted in accordance with university 
HR Policy No. HR-{random.randint(1,20):02d}. The evaluation covers teaching effectiveness, research output, 
administrative duties, and professional development.

Overall Performance Rating: {rating}
Numerical Score: {score}/100

KEY PERFORMANCE AREAS:
  Teaching Effectiveness:       {random.randint(60,100)}/100
  Research & Publications:      {random.randint(60,100)}/100
  Administrative Contribution:  {random.randint(60,100)}/100
  Teamwork & Collaboration:     {random.randint(60,100)}/100
  Professional Development:     {random.randint(60,100)}/100

COMMENTS:
{random.choice(['The employee has demonstrated exemplary performance and exceeded expectations in all key areas.', 'Performance has been satisfactory with room for growth in research output and community engagement.', 'The employee shows strong dedication to teaching and student support, with commendable service.', 'Notable improvements have been observed compared to the previous review cycle.'])}

Next Review Date: {rand_date()}

Reviewer: {hr_manager}
HR Department, {UNIVERSITY}
Date: {date}
"""

    else:  # leave_approval / job_offer / disciplinary
        text = f"""HR DOCUMENT
{UNIVERSITY}
Human Resources Department

Reference: {doc_no}
Date: {date}

Employee: {employee}
Employee ID: {emp_id}
Department: {dept}
Position: {position}

This document is issued by the Human Resources Department of {UNIVERSITY} in relation to 
employee affairs for the above-named individual.

The HR department confirms that all applicable university policies and procedures have been 
followed in preparing this document. The employee is advised to retain a copy for their personal 
records and to raise any concerns with the HR office within {random.randint(5,15)} working days.

Salary Reference: {salary} per month
Effective Date: {date}
HR Manager: {hr_manager}

This document has been issued in strict confidence and is intended solely for the named recipient. 
Unauthorized reproduction or distribution is prohibited.

HR Department
{UNIVERSITY}
Date: {date}
"""

    return text


# ══════════════════════════════════════════════════════════════════════════════
# CATEGORY 5: Financial Documents
# ══════════════════════════════════════════════════════════════════════════════

def generate_financial_document():
    dept = rand_dept()
    date = rand_date()
    doc_no = rand_doc_number("FIN")
    amount = rand_amount()
    fiscal_year = random.choice(["2023", "2024", "2025"])
    prepared_by = rand_name()
    approver = rand_name()
    vendor = random.choice([
        "Al-Amal Office Supplies Co.", "TechGear Solutions Ltd.", "Global Education Publishers",
        "SafeNet IT Systems", "Arabian Maintenance Services", "Horizon Printing House",
        "PrimeEquip Laboratory Supplies", "Gulf Stationery Traders"
    ])

    fin_subtypes = [
        "budget_report",
        "invoice",
        "expenditure_request",
        "financial_audit_summary",
        "purchase_order",
        "fund_transfer_memo",
    ]
    subtype = random.choice(fin_subtypes)

    if subtype == "budget_report":
        allocated = random.randint(50000, 500000)
        spent = random.randint(10000, allocated)
        remaining = allocated - spent
        text = f"""DEPARTMENTAL BUDGET REPORT
{UNIVERSITY}
Finance Department

Report No: {doc_no}
Department: {dept}
Fiscal Year: {fiscal_year}
Reporting Period: Q{random.randint(1,4)} {fiscal_year}
Date of Report: {date}

BUDGET SUMMARY:
{'─'*50}
Allocated Budget:          ${allocated:,}.00
Total Expenditures:        ${spent:,}.00
Remaining Balance:         ${remaining:,}.00
Utilization Rate:          {spent/allocated*100:.1f}%
{'─'*50}

EXPENDITURE BREAKDOWN:
  Personnel Costs:         ${int(spent*0.55):,}
  Equipment & Supplies:    ${int(spent*0.20):,}
  Travel & Conferences:    ${int(spent*0.10):,}
  Research Activities:     ${int(spent*0.10):,}
  Miscellaneous:           ${int(spent*0.05):,}
{'─'*50}
Total:                     ${spent:,}

NOTES:
The {dept} has maintained expenditures within the approved budget for this period. 
{'Budget utilization is on track.' if spent/allocated < 0.9 else 'The department is approaching budget limits and should exercise caution in further spending.'}
All expenditures have been verified against original invoices and purchase orders.

Prepared by: {prepared_by}
Reviewed by: {approver}
Finance Department, {UNIVERSITY}
Date: {date}
"""

    elif subtype == "invoice":
        items = [
            (random.choice(["Office Chairs (set of 5)", "Laptop Computers", "Lab Equipment", "Textbooks (bulk)", "Printer Cartridges", "Projector Unit", "Laboratory Chemicals", "Research Software License"]),
             random.randint(1, 20),
             random.randint(50, 5000))
            for _ in range(random.randint(2, 5))
        ]
        subtotal = sum(qty * price for _, qty, price in items)
        tax = subtotal * 0.15
        total = subtotal + tax
        text = f"""INVOICE
{vendor}
VAT Registration No: {random.randint(100000000, 999999999)}

Invoice No: {doc_no}
Invoice Date: {date}
Due Date: {rand_date()}

BILL TO:
{dept}
{UNIVERSITY}
{rand_city()}

ITEMS/SERVICES:
{'─'*60}
{'Description':<35} {'Qty':<6} {'Unit Price':<12} {'Total'}
{'─'*60}
"""
        for desc, qty, price in items:
            text += f"{desc:<35} {qty:<6} ${price:<11,} ${qty*price:,}\n"
        text += f"""{'─'*60}
                                              Subtotal:  ${subtotal:,.2f}
                                              VAT (15%): ${tax:,.2f}
                                              TOTAL:     ${total:,.2f}
{'─'*60}

Payment Terms: Net {random.randint(15,45)} days
Bank: {random.choice(['National Commercial Bank', 'Al-Rajhi Bank', 'Riyad Bank', 'SABB'])}
Account No: {random.randint(1000000000, 9999999999)}

This invoice has been issued for goods/services delivered to {UNIVERSITY}.
Please quote invoice number {doc_no} in all payment correspondence.

Authorized by: {prepared_by}
Date: {date}
"""

    elif subtype == "expenditure_request":
        text = f"""EXPENDITURE APPROVAL REQUEST
{UNIVERSITY}
Finance Department

Request No: {doc_no}
Date: {date}
Department: {dept}
Requested by: {prepared_by}

EXPENDITURE DETAILS:
  Purpose: {random.choice(['Equipment procurement', 'Conference registration fees', 'Research materials', 'Staff training program', 'Software license renewal', 'Laboratory supplies', 'Library acquisitions'])}
  Requested Amount: {amount}
  Vendor/Payee: {vendor}
  Expected Delivery/Completion: {rand_date()}
  Budget Line: {random.choice(['Capital Expenditure', 'Operating Expenses', 'Research Fund', 'Training & Development', 'Departmental Allocation'])}
  Fiscal Year: {fiscal_year}

JUSTIFICATION:
This expenditure is necessary to support the ongoing activities of the {dept}. 
The requested amount falls within the departmental budget allocation for fiscal year {fiscal_year}. 
All procurement procedures have been followed in accordance with university financial policies.

Supporting documents attached: {'Yes' if random.random()>0.3 else 'Pending'}
Three quotations obtained: {'Yes' if random.random()>0.4 else 'One vendor only – sole supplier justification attached'}

APPROVAL CHAIN:
Department Head:      {rand_name()}         Approved / Not Approved
Finance Officer:      {rand_name()}         Approved / Not Approved
VP Finance:           {approver}            Approved / Not Approved

Finance Department, {UNIVERSITY}
Date: {date}
"""

    elif subtype == "financial_audit_summary":
        text = f"""INTERNAL FINANCIAL AUDIT SUMMARY
{UNIVERSITY}
Office of the Internal Auditor

Audit Reference: {doc_no}
Audit Period: {fiscal_year}
Audit Date: {date}
Audited Unit: {dept}

EXECUTIVE SUMMARY:
The Internal Audit Department of {UNIVERSITY} has conducted a financial audit of the {dept} 
for the fiscal year {fiscal_year}. The audit was performed in accordance with university audit 
standards and applicable financial regulations.

AUDIT SCOPE:
  - Revenue and expenditure records
  - Procurement and purchasing activities
  - Payroll and personnel costs
  - Asset management and inventory
  - Compliance with financial policies

FINDINGS:
Overall Audit Rating: {random.choice(['Satisfactory', 'Fully Compliant', 'Minor Issues Noted', 'Requires Improvement'])}

{random.choice(['No material findings were identified during the audit period. All financial transactions were properly recorded, authorized, and supported by adequate documentation.', 'Minor discrepancies were noted in the petty cash management. Recommendations have been issued and corrective actions are expected within 30 days.', 'The department demonstrated strong internal controls and accurate financial reporting. Budget utilization was appropriate and well-documented.'])}

RECOMMENDATIONS:
  1. Ensure all vendor invoices are received and filed within 5 working days of goods receipt.
  2. Reconcile departmental accounts on a monthly basis and submit reconciliation reports to Finance.
  3. Strengthen the approval workflow for expenditures exceeding ${random.randint(1000,10000):,}.

CONCLUSION:
The {dept} maintains {random.choice(['adequate', 'strong', 'reasonable'])} financial controls. 
Continued adherence to university financial policies is recommended.

Prepared by: {prepared_by}
Chief Internal Auditor: {approver}
{UNIVERSITY}
Date: {date}
"""

    else:  # purchase_order / fund_transfer_memo
        items = [(random.choice(["Computer Equipment", "Lab Chemicals", "Office Furniture", "Books & Journals", "Software License"]), random.randint(1,10), random.randint(100,5000)) for _ in range(3)]
        total = sum(q*p for _,q,p in items)
        text = f"""PURCHASE ORDER / FINANCIAL MEMO
{UNIVERSITY}
Finance & Procurement Department

Document No: {doc_no}
Date: {date}
Department: {dept}
Vendor: {vendor}

This document authorizes procurement of the following items/services:

{'─'*55}
{'Item':<30} {'Qty':<6} {'Unit Price':<12} {'Total'}
{'─'*55}
"""
        for item, qty, price in items:
            text += f"{item:<30} {qty:<6} ${price:<11,} ${qty*price:,}\n"
        text += f"""{'─'*55}
                                   GRAND TOTAL:  ${total:,}

Payment Terms: Net 30 days
Authorized Budget: {fiscal_year} Departmental Fund
Fund Source: {random.choice(['Operating Budget', 'Research Grant', 'Capital Budget', 'Development Fund'])}

This purchase order is valid for {random.randint(30,90)} days from the date of issue.
All deliveries must be accompanied by this purchase order number: {doc_no}.

Prepared by: {prepared_by}
Approved by: {approver}
Finance Department, {UNIVERSITY}
Date: {date}
"""

    return text


# ══════════════════════════════════════════════════════════════════════════════
# Main generation logic
# ══════════════════════════════════════════════════════════════════════════════

CATEGORIES = [
    (0, "Official Correspondence",       generate_official_correspondence),
    (1, "Administrative Requests",       generate_administrative_request),
    (2, "Meeting Minutes",               generate_meeting_minutes),
    (3, "Academic Documents",            generate_academic_document),
    (4, "Human Resources Documents",     generate_hr_document),
    (5, "Financial Documents",           generate_financial_document),
]

DOCS_PER_CATEGORY = 100
TOTAL_DOCS = len(CATEGORIES) * DOCS_PER_CATEGORY


def main():
    workspace = Path(__file__).parent.parent
    dataset_dir = workspace / "data" / "dataset"
    labels_path = workspace / "data" / "labels.csv"

    dataset_dir.mkdir(parents=True, exist_ok=True)

    doc_id = 1
    rows = []

    for cat_id, cat_name, generator_fn in CATEGORIES:
        print(f"Generating {DOCS_PER_CATEGORY} documents for: {cat_name} ...")
        for _ in range(DOCS_PER_CATEGORY):
            text = generator_fn()
            filename = f"doc_{doc_id:04d}.txt"
            filepath = dataset_dir / filename
            filepath.write_text(text, encoding="utf-8")
            rows.append({"filename": filename, "category": cat_name, "category_id": cat_id})
            doc_id += 1

    # Shuffle rows for good measure
    random.shuffle(rows)

    with open(labels_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["filename", "category", "category_id"])
        writer.writeheader()
        writer.writerows(rows)

    print(f"\n✓ Generated {doc_id - 1} documents in {dataset_dir}")
    print(f"✓ Labels saved to {labels_path}")

    # Quick stats
    from collections import Counter
    counts = Counter(r["category"] for r in rows)
    print("\nDocument counts per category:")
    for cat, cnt in sorted(counts.items()):
        print(f"  {cat}: {cnt}")


if __name__ == "__main__":
    main()
