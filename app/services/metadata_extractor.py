"""
app/services/metadata_extractor.py
----------------------------------
Automated institutional metadata extraction combining regex patterns,
spaCy Named Entity Recognition (NER), and frequency-based keyphrase ranking.
Supports both English and Arabic administrative document conventions.
"""
import re
import logging
from datetime import datetime
from typing import Dict, Any, Optional, List
from collections import Counter

logger = logging.getLogger(__name__)

# Attempt to load spaCy model
try:
    import spacy
    nlp = spacy.load('en_core_web_sm')
except Exception as e:
    logger.warning(f"spaCy model not loaded: {e}. Will use regex heuristics.")
    nlp = None

DEPARTMENTS = [
    ('Computer Engineering - Al-Nahrain University', ['computer engineering', 'al-nahrain', 'هندسة الحاسوب', 'النهرين']),
]

STOP_WORDS = set([
    'the', 'and', 'to', 'of', 'a', 'in', 'is', 'that', 'for', 'it', 'as', 'was', 'with', 'on', 'by',
    'at', 'from', 'this', 'be', 'are', 'or', 'an', 'will', 'have', 'has', 'not', 'we', 'you', 'our',
    'hereby', 'dear', 'sincerely', 'regards', 'respectfully', 'undersigned',
    'في', 'من', 'إلى', 'على', 'عن', 'مع', 'هذا', 'هذه', 'تم', 'أن', 'هو', 'هي', 'كل', 'بعد', 'ذلك',
    'يرجى', 'السيد', 'السيدة', 'الدكتور', 'المحترم', 'تحية', 'طيبة', 'وبعد'
])


class MetadataExtractor:
    """Service to automatically extract structured administrative metadata from document text."""

    def extract(self, text: str) -> Dict[str, Any]:
        """Extract all metadata fields and return as a dictionary."""
        if not text:
            return {
                'document_number': None,
                'date': None,
                'subject': None,
                'sender': None,
                'recipient': None,
                'department': None,
                'keywords': '',
            }

        doc_num = self.extract_document_number(text)
        date_val = self.extract_date(text)
        subject = self.extract_subject(text)
        sender = self.extract_sender(text)
        recipient = self.extract_recipient(text)
        department = self.extract_department(text)
        keywords_list = self.extract_keywords(text)
        keywords_str = ', '.join(keywords_list) if isinstance(keywords_list, list) else (keywords_list or '')

        return {
            'document_number': doc_num,
            'date': date_val,
            'subject': subject,
            'sender': sender,
            'recipient': recipient,
            'department': department,
            'keywords': keywords_str,
        }

    def extract_document_number(self, text: str) -> Optional[str]:
        """Extract reference or document number using regex patterns."""
        patterns = [
            # Explicit reference / number line: e.g. Ref: ADM-2024-001, Ref No: ADM-9024, No.: 1234
            r'\b(?:Reference|Ref(?:\s*No\.?)?|Doc(?:\s*No\.?)?|Document(?:\s*No\.?)?|Number|رقم\s+القيد|رقم\s+الإشارة|الرقم)\s*[:：#]\s*([A-Za-z0-9\-_/]{3,30})',
            # Standalone institutional standard code like DOC-12345 or UNI-ADM-001 or ADM-9024
            r'\b([A-Z]{2,5}[-_/][A-Z0-9]{2,6}[-_/][0-9]{2,6})\b',
            r'\b([A-Z]{2,5}[-_][0-9]{3,6})\b',
            r'\b(?:Ref|No\.)\s*[:：#]?\s*([A-Za-z0-9\-_/]{3,30})\b',
        ]
        for pat in patterns:
            match = re.search(pat, text, re.IGNORECASE)
            if match:
                res = match.group(1).strip()
                if res.lower() not in ('ument', 'document', 'official', 'reference', 'number', 'none'):
                    if len(res) >= 3 and (not res.isdigit() or len(res) >= 4):
                        return res
        return None

    def extract_date(self, text: str) -> Optional[str]:
        """Extract date in YYYY-MM-DD standard format."""
        # YYYY-MM-DD or YYYY/MM/DD
        match = re.search(r'\b(20\d{2})[-/](0[1-9]|1[0-2])[-/](0[1-9]|[12]\d|3[01])\b', text)
        if match:
            return f"{match.group(1)}-{match.group(2)}-{match.group(3)}"

        # DD/MM/YYYY or DD-MM-YYYY
        match = re.search(r'\b(0[1-9]|[12]\d|3[01])[-/](0[1-9]|1[0-2])[-/](20\d{2})\b', text)
        if match:
            return f"{match.group(3)}-{match.group(2)}-{match.group(1)}"

        # Month DD, YYYY (e.g. October 15, 2024)
        match = re.search(r'\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),?\s+(20\d{2})\b', text, re.IGNORECASE)
        if match:
            try:
                d_str = f"{match.group(1)} {match.group(2)} {match.group(3)}"
                dt = datetime.strptime(d_str, '%B %d %Y')
                return dt.strftime('%Y-%m-%d')
            except ValueError:
                pass

        # DD Month YYYY (e.g. 15 October 2024)
        match = re.search(r'\b(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|October|November|December)\s+(20\d{2})\b', text, re.IGNORECASE)
        if match:
            try:
                d_str = f"{match.group(1)} {match.group(2)} {match.group(3)}"
                dt = datetime.strptime(d_str, '%d %B %Y')
                return dt.strftime('%Y-%m-%d')
            except ValueError:
                pass

        return None

    def extract_subject(self, text: str) -> Optional[str]:
        """Extract subject line of document."""
        patterns = [
            r'(?:Subject|Re|Regarding|الموضوع|بشأن)\s*[:：\-]\s*([^\n\r]+)',
            r'(?:Title|العنوان)\s*[:：\-]\s*([^\n\r]+)',
        ]
        for pat in patterns:
            match = re.search(pat, text, re.IGNORECASE)
            if match:
                subj = match.group(1).strip()
                if len(subj) > 3:
                    return subj[:160]

        # Fallback: check first non-empty line
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        if lines:
            first_line = lines[0]
            if len(first_line) < 100 and not first_line.startswith(('http', 'No.', 'Ref', 'Date')):
                return first_line

        return None

    def extract_sender(self, text: str) -> Optional[str]:
        """Extract sender entity or person."""
        patterns = [
            r'(?:From|Sender|Requester|من|المرسل|مقدم\s+الطلب|المشرف)\s*[:：\-]\s*([^\n\r]+)',
            r'(?:Signed|Approved\s+by|Certified\s+by|توقيع)\s*[:：\-]\s*([^\n\r]+)',
        ]
        for pat in patterns:
            match = re.search(pat, text, re.IGNORECASE)
            if match:
                sender = match.group(1).strip()
                if len(sender) > 2 and len(sender) < 80:
                    return sender

        # spaCy NER fallback
        if nlp:
            try:
                doc = nlp(text[:1500])
                for ent in doc.ents:
                    if ent.label_ in ('PERSON', 'ORG') and len(ent.text) > 3:
                        return ent.text.strip()
            except Exception:
                pass

        return None

    def extract_recipient(self, text: str) -> Optional[str]:
        """Extract recipient entity or person."""
        patterns = [
            r'(?:To|Recipient|Addressee|إلى|المستلم|السيد\s*/|عناية)\s*[:：\-]\s*([^\n\r]+)',
        ]
        for pat in patterns:
            match = re.search(pat, text, re.IGNORECASE)
            if match:
                recipient = match.group(1).strip()
                if len(recipient) > 2 and len(recipient) < 80:
                    return recipient

        return None

    def extract_department(self, text: str) -> Optional[str]:
        """Return the single institutional department (single-department system)."""
        return 'Computer Engineering - Al-Nahrain University'

    def extract_keywords(self, text: str, top_n: int = 8) -> List[str]:
        """Extract top N distinctive keywords based on token frequency."""
        # Tokenize alphanumeric words (English and Arabic)
        tokens = re.findall(r'[a-zA-Z\u0600-\u06FF]{3,}', text.lower())
        meaningful_tokens = [
            t for t in tokens
            if t not in STOP_WORDS and not t.isdigit() and len(t) > 2
        ]
        if not meaningful_tokens:
            return ['document', 'administrative', 'university']

        counts = Counter(meaningful_tokens)
        top_pairs = counts.most_common(top_n)
        return [word for word, _ in top_pairs]

