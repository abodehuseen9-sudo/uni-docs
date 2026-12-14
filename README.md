# AI-Based Intelligent Administrative Document Automation System for Universities

An intelligent, full-stack administrative automation platform tailored for academic institutions. Built with **Python, Flask, scikit-learn, spaCy, PyMuPDF, python-docx, Tesseract OCR, ReportLab, and Bootstrap 5**.

---

## Key Features

1. **AI Document Classification (Phase 4)**:
   - Trained TF-IDF + MultinomialNB/LinearSVC machine learning pipeline (`ml/model.joblib`).
   - 100% classification accuracy on institutional categories compared to 67.9% rule-based baseline.
   - Real-time confidence scoring and automated heuristic fallback.

2. **Unified Document Extraction & OCR (Phase 3)**:
   - PyMuPDF (`fitz`) native text extraction for digital PDFs.
   - Automatic fallback to Tesseract OCR (bilingual Arabic `ara` and English `eng`) for scanned PDFs and image documents.
   - Word document extraction (`python-docx`) for text and tabular data.

3. **Intelligent Metadata Extraction (Phase 5)**:
   - Automated extraction of Document Numbers, Dates, Subjects, Senders, Recipients, Departments, and Keywords using regex heuristics and spaCy Named Entity Recognition (NER).
   - Pre-fills metadata into a split-screen verification interface.

4. **Document Generation Wizard (Phase 2)**:
   - Step-by-step wizard for Official Letters, Administrative Requests, and Meeting Minutes.
   - Live interactive A4 preview with real-time text reflection.
   - High-fidelity PDF generation via ReportLab and Word `.docx` generation via python-docx.

5. **Institutional Archive & Search (Phase 6)**:
   - Full-text search and faceted filtering (Category, Department, Date Range).
   - Live debounce auto-complete search API (`/archive/api/search`).
   - Secure, permission-checked document downloads.

6. **Interactive Workflow & Kanban Board (Phase 7)**:
   - HTML5 Drag-and-Drop Kanban tracking across Pending, Under Review, Approved, and Rejected stages.
   - Real-time AJAX updates (`/workflow/api/update-status`) with dynamic DOM counters and toast notifications.
   - Complete chronological audit history trails (`DocumentHistory`).
   - Executive PDF analytics reports generated with ReportLab.

7. **Auth & Role-Based Access Control (RBAC) (Phase 1)**:
   - Instant activation on registration; first user automatically designated as `admin`.
   - Granular departmental scoping: staff members are restricted to their own department's documents while administrators maintain universal oversight.
   - Bilingual user interface (Arabic RTL and English LTR) with a Sleek Monochrome / Black design system and Dark/Light mode toggle.

---

## System Architecture & Project Structure

```
university-docs/
├── app/
│   ├── __init__.py               # Flask application factory
│   ├── config.py                 # Development, Testing, Production configs
│   ├── models.py                 # SQLAlchemy models (User, Category, Document, Workflow, History)
│   ├── extensions.py             # db, login_manager, migrate, csrf
│   ├── utils.py                  # RBAC decorators and document permission guards
│   ├── auth/                     # Authentication & User Management blueprint
│   ├── documents/                # Intake, split-screen verify, upload blueprint
│   ├── generation/               # Document generation wizard & export blueprint
│   ├── archive/                  # Search & archival repository blueprint
│   ├── workflow/                 # Kanban board & review queue blueprint
│   ├── dashboard/                # Analytics & executive reporting blueprint
│   ├── services/
│   │   ├── classifier.py         # AI document classifier service
│   │   ├── metadata_extractor.py # Regex + spaCy metadata extractor
│   │   ├── text_extraction.py    # PyMuPDF & Tesseract OCR engine
│   │   ├── pdf_generator.py      # ReportLab PDF generator
│   │   └── word_generator.py     # python-docx Word generator
│   ├── static/                   # Design system CSS, JS, SVG assets
│   └── templates/                # Jinja2 templates (RTL/LTR, Dark/Light)
├── ai/                           # Modular AI import package (extract, classifier, metadata)
├── ml/
│   ├── generate_dataset.py       # Generates 402 synthetic institutional documents
│   ├── train.py                  # Trains and cross-validates ML models
│   ├── evaluate.py               # Generates evaluation reports & confusion matrix
│   ├── baseline_keywords.py      # Rule-based keyword baseline classifier
│   └── model.joblib              # Serialized winning classification model
├── results/
│   ├── training_report.txt       # Training performance summary
│   ├── evaluation_report.txt     # Test split comparison vs baseline
│   └── confusion_matrix.png      # High-resolution confusion matrix chart
├── tests/                        # 80 automated pytest test cases (100% passing)
├── data/                         # Uploads directory and dataset files
├── seed.py                       # Seeds categories, demo accounts, and 50 documents
├── run.py                        # Application entrypoint
└── requirements.txt              # Pinned Python package dependencies
```

---

## Installation & Setup

### 1. Prerequisites
- Python 3.10+
- Tesseract OCR (with Arabic and English language packs):
  ```bash
  sudo apt install tesseract-ocr tesseract-ocr-ara -y
  ```

### 2. Virtual Environment & Dependencies
```bash
# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate

# Install required dependencies
pip install -r requirements.txt

# Download spaCy English model
python -m spacy download en_core_web_sm
```

### 3. Environment Configuration
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
By default, `.env` is configured to use zero-config SQLite (`sqlite:///university_docs.db`).
To use MySQL, update `DATABASE_URL` in `.env`:
```
DATABASE_URL=mysql+pymysql://username:password@localhost/university_docs
```

---

## Database Seeding

Run the seed script to populate categories, administrative accounts, and 50 realistic documents across all stages:
```bash
python seed.py
```

### Default Credentials
| Role | Username | Password | Department |
|---|---|---|---|
| **Administrator (Project Owner)** | `3bod` | `admin123` | General Administration |
| **System Administrator** | `admin` | `admin123` | IT Administration |
| **Staff (HR)** | `staff_hr` | `staff123` | Human Resources |
| **Staff (Academic)** | `staff_academic` | `staff123` | Academic Affairs |
| **Staff (Finance)** | `staff_finance` | `staff123` | Finance & Budget |

---

## Running the Application

Start the Flask development server:
```bash
python run.py
```
Open your browser and navigate to:
```
http://localhost:5000/
```

---

## Running the Machine Learning Pipeline

```bash
# 1. Generate synthetic labeled dataset (402 documents across 6 categories)
python ml/generate_dataset.py

# 2. Train classifiers with 5-fold cross-validation and save ml/model.joblib
python ml/train.py

# 3. Evaluate ML model vs keyword baseline and generate confusion matrix
python ml/evaluate.py
```

---

## Running the Test Suite

Run all 80 automated unit and integration tests:
```bash
./venv/bin/pytest -v
```
All 80 tests pass with a 100% success rate across access control, authentication, document generation, text extraction, OCR fallback, AI classification, metadata parsing, archive searching, and workflow transitions.

