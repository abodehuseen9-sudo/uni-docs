"""
app/services/classifier.py
--------------------------
Document classification service using trained scikit-learn pipeline (TF-IDF + MultinomialNB/LinearSVC)
with automated keyword heuristic fallback for resilience.
"""
import os
import re
import joblib
import logging
from pathlib import Path
from typing import Dict, Any, Optional
from flask import current_app

logger = logging.getLogger(__name__)

CATEGORY_MAP = [
    (1, 'Official Correspondence', 'المراسلات الرسمية'),
    (2, 'Administrative Requests', 'الطلبات الإدارية'),
    (3, 'Meeting Minutes', 'محاضر الاجتماعات'),
    (4, 'Academic Documents', 'الوثائق الأكاديمية'),
    (5, 'Human Resources Documents', 'وثائق الموارد البشرية'),
    (6, 'Financial Documents', 'الوثائق المالية'),
]

CATEGORY_NAMES = [c[1] for c in CATEGORY_MAP]
CATEGORY_NAMES_AR = [c[2] for c in CATEGORY_MAP]

KEYWORDS = {
    1: [
        'correspondence', 'official', 'notification', 'letter', 'directives', 'memo', 
        'circular', 'announcement', 'addressed to', 'hereby notify', 'formal notice',
        'مراسلة', 'خطاب', 'رسمي', 'تعميم', 'إشعار', 'بيان', 'مذكرة رسمية'
    ],
    2: [
        'request', 'application', 'approval', 'permission', 'leave', 'requisition', 
        'petition', 'seeking approval', 'kindly request', 'administrative request',
        'طلب', 'موافقة', 'إجازة', 'استدعاء', 'تصريح', 'التماس', 'طلب إداري'
    ],
    3: [
        'minutes', 'meeting', 'attendees', 'agenda', 'resolutions', 'quorum', 
        'adjourned', 'discussed', 'unanimously', 'presided by', 'meeting minutes',
        'محضر', 'اجتماع', 'حضور', 'جدول أعمال', 'قرارات', 'محضر اجتماع', 'جلسة'
    ],
    4: [
        'graduation project', 'project plan', 'capstone', 'senior project', 'thesis', 
        'dissertation', 'syllabus', 'curriculum', 'course outline', 'credit hours', 
        'transcript', 'grades', 'gpa', 'academic', 'semester', 'degree', 
        'faculty of engineering', 'computer science', 'bachelor', 'master', 
        'student', 'enrollment', 'dean of academic', 'course code', 'academic supervisor',
        'مشروع تخرج', 'خطة بحث', 'خطة مشروع', 'أكاديمي', 'كشف درجات', 'معدل', 
        'طالب', 'تسجيل', 'أطروحة', 'رسالة ماجستير', 'سيمينار', 'كلية الهندسة'
    ],
    5: [
        'employee', 'employment contract', 'salary', 'recruitment', 'hr', 'personnel', 
        'promotion', 'payroll', 'job offer', 'resignation', 'termination of employment', 
        'performance review', 'probation period', 'human resources department',
        'موظف', 'عقد عمل', 'راتب', 'موارد بشرية', 'ترقية', 'تعيين', 'إنهاء خدمة', 'تقييم أداء'
    ],
    6: [
        'financial', 'invoice', 'budget', 'payment', 'expenditure', 'audit', 'fiscal', 
        'purchase order', 'reimbursement', 'receipt', 'vendor', 'billing', 'accounts payable',
        'مالي', 'فاتورة', 'ميزانية', 'صرف', 'مدفوعات', 'حسابات', 'سند قبض', 'أمر شراء'
    ],
}


class DocumentClassifier:
    _instance = None

    def __init__(self, model_path: Optional[str] = None):
        self.model = None
        self.model_path = model_path
        self._load()

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _resolve_model_path(self) -> Optional[str]:
        if self.model_path and os.path.exists(self.model_path):
            return self.model_path
        try:
            if current_app:
                cfg_path = current_app.config.get('MODEL_PATH')
                if cfg_path and os.path.exists(cfg_path):
                    return cfg_path
        except RuntimeError:
            pass

        # Try relative to project root
        project_root = Path(__file__).resolve().parent.parent.parent
        candidate = project_root / 'ml' / 'model.joblib'
        if candidate.exists():
            return str(candidate)
        return None

    def _load(self):
        path = self._resolve_model_path()
        if path:
            try:
                self.model = joblib.load(path)
                logger.info(f"Loaded document classifier model from {path}")
            except Exception as e:
                logger.error(f"Failed to load document classifier model from {path}: {e}")
                self.model = None

    def _clean_text(self, text: str) -> str:
        text = text.lower()
        text = re.sub(r'[^a-zA-Z0-9\u0600-\u06FF\s]', ' ', text)
        return re.sub(r'\s+', ' ', text).strip()

    def _extract_header_context(self, text: str) -> str:
        """Extract the header/top lines and priority fields that identify document type."""
        lines = [line.strip() for line in text.strip().splitlines() if line.strip()]
        top_lines = lines[:15]
        keyword_lines = [l for l in lines[15:60] if any(tag in l.lower() for tag in [
            'project title', 'subject:', 'regarding:', 're:', 'title:', 'abstract:', 
            'thesis:', 'document type:', 'reference:'
        ])]
        return " ".join(top_lines + keyword_lines)

    def predict(self, text: str) -> Dict[str, Any]:
        """
        Predict category for the given text using hybrid ML + Knowledge Prior pipeline.
        Returns:
            category_id (1-indexed for database)
            category_name (English)
            category_name_ar (Arabic)
            confidence (float between 0 and 1)
            all_scores (dict mapping category name to probability score)
            method ('ml_pipeline', 'hybrid_ensemble', or 'keyword_fallback')
        """
        if not text or len(text.strip()) < 10:
            return self._default_fallback("Text is too short for reliable classification")

        # Reload model if it wasn't loaded during initialization
        if self.model is None:
            self._load()

        # Compute domain keyword evidence
        text_lower = text.lower()
        kw_scores = {}
        for cat_id, terms in KEYWORDS.items():
            kw_scores[cat_id] = sum(1 for kw in terms if kw in text_lower)
        total_kw_hits = sum(kw_scores.values())

        if self.model is not None:
            try:
                header = self._extract_header_context(text)
                augmented = f"{header} {header} {text}"
                cleaned = self._clean_text(augmented)

                pred_idx = int(self.model.predict([cleaned])[0])
                all_scores = {}
                proba = None

                if hasattr(self.model, "predict_proba"):
                    proba = self.model.predict_proba([cleaned])[0]
                elif hasattr(self.model, "decision_function"):
                    df_scores = self.model.decision_function([cleaned])[0]
                    exp_s = [2.71828 ** s for s in df_scores]
                    tot = sum(exp_s) or 1.0
                    proba = [s / tot for s in exp_s]

                if proba is not None and len(proba) == len(CATEGORY_NAMES):
                    # Check if hybrid fusion is beneficial
                    if total_kw_hits > 0:
                        kw_prior = [kw_scores[i+1] / total_kw_hits for i in range(len(CATEGORY_NAMES))]
                        ml_conf = float(proba[pred_idx])

                        # Adaptive blending: give domain knowledge higher weight if ML is uncertain
                        if ml_conf < 0.65 or max(kw_prior) >= 0.50:
                            weight_ml = 0.55 if ml_conf >= 0.50 else 0.35
                            weight_kw = 1.0 - weight_ml
                            fused = [weight_ml * proba[i] + weight_kw * kw_prior[i] for i in range(len(CATEGORY_NAMES))]
                            best_idx = int(max(range(len(fused)), key=lambda i: fused[i]))
                            confidence = min(0.99, float(fused[best_idx]))
                            all_scores = {CATEGORY_NAMES[i]: round(float(fused[i]), 4) for i in range(len(fused))}
                            return {
                                'category_id': best_idx + 1,
                                'category_name': CATEGORY_NAMES[best_idx],
                                'category_name_ar': CATEGORY_NAMES_AR[best_idx],
                                'confidence': round(confidence, 4),
                                'all_scores': all_scores,
                                'method': 'hybrid_ensemble'
                            }

                    # Pure ML confident
                    confidence = float(proba[pred_idx])
                    all_scores = {CATEGORY_NAMES[i]: round(float(proba[i]), 4) for i in range(len(proba))}

                cat_id = pred_idx + 1
                return {
                    'category_id': cat_id,
                    'category_name': CATEGORY_NAMES[pred_idx],
                    'category_name_ar': CATEGORY_NAMES_AR[pred_idx],
                    'confidence': round(confidence, 4),
                    'all_scores': all_scores,
                    'method': 'ml_pipeline'
                }
            except Exception as e:
                logger.warning(f"ML classification failed, falling back to keywords: {e}")

        return self._keyword_fallback(text)

    def _keyword_fallback(self, text: str) -> Dict[str, Any]:
        """Rule-based keyword scoring fallback."""
        text_lower = text.lower()
        scores = {}
        for cat_id, terms in KEYWORDS.items():
            scores[cat_id] = sum(1 for kw in terms if kw in text_lower)

        best_cat_id = max(scores, key=lambda k: scores[k])
        total_hits = sum(scores.values())

        if total_hits == 0:
            best_cat_id = 1
            confidence = 0.40
            all_scores = {c[1]: 1.0 / len(CATEGORY_MAP) for c in CATEGORY_MAP}
        else:
            confidence = min(0.95, max(0.60, scores[best_cat_id] / total_hits))
            all_scores = {CATEGORY_MAP[i-1][1]: round(scores[i] / total_hits, 4) for i in range(1, 7)}

        idx = best_cat_id - 1
        return {
            'category_id': best_cat_id,
            'category_name': CATEGORY_NAMES[idx],
            'category_name_ar': CATEGORY_NAMES_AR[idx],
            'confidence': round(confidence, 4),
            'all_scores': all_scores,
            'method': 'keyword_fallback'
        }

    def _default_fallback(self, reason: str) -> Dict[str, Any]:
        return {
            'category_id': 1,
            'category_name': CATEGORY_NAMES[0],
            'category_name_ar': CATEGORY_NAMES_AR[0],
            'confidence': 0.0,
            'all_scores': {c: 0.0 for c in CATEGORY_NAMES},
            'method': f'default ({reason})'
        }

