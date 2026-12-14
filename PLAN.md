# AI-Based Intelligent Administrative Document Automation System for Universities
## Implementation Plan

### Key Decisions

1. **App Factory Pattern**: `create_app()` in `app/__init__.py` with config object from `.env`
2. **Blueprints**: auth, documents, generation, archive, workflow, dashboard — each in its own folder
3. **Database**: MySQL via PyMySQL + SQLAlchemy ORM; Alembic migrations via Flask-Migrate
4. **ML Strategy**: Train both MultinomialNB and LinearSVC; select by 5-fold CV F1-macro; save winner as `model.joblib`
5. **OCR Fallback**: PyMuPDF extracts text; if `len(text.strip()) < 50` after extraction, fall back to pytesseract
6. **PDF Generation**: ReportLab for output PDFs; python-docx for Word export
7. **Auth**: Flask-Login with `login_required` + custom `roles_required(*roles)` decorator
8. **Dark/Light Mode**: CSS custom properties toggled via `data-theme` attribute on `<html>`; saved in `localStorage`
9. **RTL/LTR**: `dir` attribute on `<html>` toggled similarly; fonts loaded conditionally
10. **File Security**: `werkzeug.utils.secure_filename`, extension allowlist, 16MB size limit, uploads stored outside web root
11. **CSRF**: Flask-WTF CSRFProtect on all POST forms; AJAX calls include `X-CSRFToken` header

---

### File Structure

```
university-docs/
├── app/
│   ├── __init__.py            # create_app factory
│   ├── config.py              # Config classes (Dev/Prod/Test)
│   ├── extensions.py          # db, login_manager, migrate, csrf, bcrypt
│   ├── models.py              # SQLAlchemy models
│   ├── auth/
│   │   ├── __init__.py
│   │   ├── routes.py
│   │   └── forms.py
│   ├── documents/
│   │   ├── __init__.py
│   │   ├── routes.py
│   │   └── forms.py
│   ├── generation/
│   │   ├── __init__.py
│   │   ├── routes.py
│   │   └── forms.py
│   ├── archive/
│   │   ├── __init__.py
│   │   └── routes.py
│   ├── workflow/
│   │   ├── __init__.py
│   │   └── routes.py
│   ├── dashboard/
│   │   ├── __init__.py
│   │   └── routes.py
│   ├── services/
│   │   ├── text_extraction.py  # PyMuPDF + docx + OCR fallback
│   │   ├── classifier.py       # load joblib model, predict
│   │   ├── metadata_extractor.py # regex + spaCy
│   │   ├── pdf_generator.py    # ReportLab
│   │   └── word_generator.py   # python-docx
│   ├── templates/
│   │   ├── base.html           # sidebar layout, dark/light toggle, RTL
│   │   ├── auth/
│   │   ├── dashboard/
│   │   ├── documents/
│   │   ├── generation/
│   │   ├── archive/
│   │   ├── workflow/
│   │   └── errors/
│   └── static/
│       ├── css/
│       │   ├── design-system.css
│       │   └── main.css
│       ├── js/
│       │   ├── main.js
│       │   ├── theme.js
│       │   └── charts.js
│       └── img/
│           └── logo.svg
├── ml/
│   ├── generate_dataset.py
│   ├── train.py
│   ├── evaluate.py
│   ├── baseline_keywords.py
│   └── model.joblib            # generated after training
├── data/
│   ├── dataset/                # generated text files
│   ├── labels.csv              # generated labels
│   └── uploads/                # user uploads (gitignored)
├── results/
│   ├── evaluation_report.txt
│   └── confusion_matrix.png
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_documents.py
│   ├── test_extraction.py
│   ├── test_classification.py
│   ├── test_search.py
│   ├── test_workflow.py
│   └── test_access_control.py
├── seed.py
├── run.py
├── requirements.txt
├── schema.sql
├── README.md
├── .env.example
└── PROGRESS.md
```

---

### Phase Execution Order

| Phase | Content | Status |
|-------|---------|--------|
| 1 | Setup, config, models, auth+RBAC, base layout | ⏳ |
| 2 | Document generation wizard | ⏳ |
| 3 | Upload, extraction, OCR | ⏳ |
| 4 | Dataset generation, ML training, evaluation | ⏳ |
| 5 | Metadata extraction + verification UI | ⏳ |
| 6 | Archive, search, filters, download | ⏳ |
| 7 | Workflow Kanban + timeline, dashboard, reports | ⏳ |
| 8 | Seed data, tests, README, final polish | ⏳ |

