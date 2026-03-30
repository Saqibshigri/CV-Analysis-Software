"""
Resume Parser — extracts structured data from PDF, DOCX, and TXT files.
Uses PyMuPDF for PDF extraction.
"""

import re
import os
from typing import Dict, Any, List, Optional


# ── Optional heavy imports ────────────────────────────────────────────────────
try:
    import fitz          # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False

try:
    from docx import Document as DocxDocument
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False


# ── Skill / keyword databases ─────────────────────────────────────────────────
TECH_SKILLS = {
    # Languages
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust",
    "ruby", "php", "swift", "kotlin", "scala", "r", "matlab", "perl", "bash",
    "shell", "sql", "html", "css", "sass", "less",
    # Frameworks / Libraries
    "react", "angular", "vue", "django", "flask", "fastapi", "spring", "node.js",
    "nodejs", "express", "rails", "laravel", "tensorflow", "pytorch", "keras",
    "scikit-learn", "pandas", "numpy", "opencv", "nltk", "spacy", "huggingface",
    "langchain", "openai",
    # Databases
    "mysql", "postgresql", "mongodb", "redis", "elasticsearch", "cassandra",
    "sqlite", "oracle", "dynamodb", "firebase",
    # Cloud / DevOps
    "aws", "azure", "gcp", "docker", "kubernetes", "terraform", "ansible",
    "jenkins", "github actions", "circleci", "linux", "nginx", "apache",
    # Tools
    "git", "github", "gitlab", "jira", "confluence", "postman", "swagger",
    "figma", "tableau", "power bi", "excel", "powerpoint",
}

SOFT_SKILLS = {
    "leadership", "communication", "teamwork", "problem solving", "critical thinking",
    "time management", "adaptability", "creativity", "collaboration", "mentoring",
    "project management", "agile", "scrum", "kanban", "strategic planning",
    "decision making", "analytical", "detail oriented", "self motivated",
}

DEGREE_PATTERNS = [
    r"\b(b\.?s\.?|bachelor(?:'s)?(?:\s+of\s+science)?)\b",
    r"\b(b\.?a\.?|bachelor(?:'s)?(?:\s+of\s+arts)?)\b",
    r"\b(m\.?s\.?|master(?:'s)?(?:\s+of\s+science)?)\b",
    r"\b(m\.?b\.?a\.?|master(?:'s)?(?:\s+of\s+business)?)\b",
    r"\b(ph\.?d\.?|doctor(?:ate)?(?:\s+of\s+philosophy)?)\b",
    r"\b(associate(?:'s)?(?:\s+degree)?)\b",
    r"\b(b\.?e\.?|bachelor(?:'s)?(?:\s+of\s+engineering)?)\b",
]

SECTION_HEADERS = {
    "experience" : ["experience", "work experience", "employment", "work history",
                    "professional experience", "career history"],
    "education"  : ["education", "academic background", "qualifications",
                    "academic qualifications", "educational background"],
    "skills"     : ["skills", "technical skills", "core competencies", "competencies",
                    "technologies", "tools", "expertise"],
    "projects"   : ["projects", "personal projects", "key projects", "notable projects"],
    "certifications": ["certifications", "certificates", "licenses", "accreditations"],
    "summary"    : ["summary", "profile", "objective", "about me", "professional summary"],
    "awards"     : ["awards", "honors", "achievements", "accomplishments"],
    "languages"  : ["languages", "language skills"],
    "publications": ["publications", "research", "papers", "articles"],
}


class ResumeParser:
    """End-to-end resume parser supporting PDF, DOCX, and TXT."""

    # ── Public API ─────────────────────────────────────────────────────────
    def parse(self, filepath: str) -> Dict[str, Any]:
        ext = os.path.splitext(filepath)[1].lower()
        if ext == '.pdf':
            raw_text, pages = self._extract_pdf(filepath)
        elif ext in ('.docx', '.doc'):
            raw_text, pages = self._extract_docx(filepath)
        else:
            raw_text, pages = self._extract_txt(filepath)

        return self._analyze(raw_text, pages, filepath)

    # ── Extractors ─────────────────────────────────────────────────────────
    def _extract_pdf(self, path: str):
        if not PYMUPDF_AVAILABLE:
            raise RuntimeError("PyMuPDF not installed. Run: pip install PyMuPDF")
        doc   = fitz.open(path)
        pages = []
        full  = []
        for page in doc:
            text = page.get_text("text")
            pages.append(text)
            full.append(text)
        doc.close()
        return "\n".join(full), pages

    def _extract_docx(self, path: str):
        if not DOCX_AVAILABLE:
            raise RuntimeError("python-docx not installed. Run: pip install python-docx")
        doc   = DocxDocument(path)
        paras = [p.text for p in doc.paragraphs]
        text  = "\n".join(paras)
        return text, [text]

    def _extract_txt(self, path: str):
        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            text = f.read()
        return text, [text]

    # ── Core Analyzer ──────────────────────────────────────────────────────
    def _analyze(self, text: str, pages: List[str], filepath: str) -> Dict[str, Any]:
        lines = [l.strip() for l in text.split('\n') if l.strip()]
        sections = self._identify_sections(lines)

        return {
            "raw_text"       : text,
            "page_count"     : len(pages),
            "word_count"     : len(text.split()),
            "name"           : self._extract_name(lines, text),
            "email"          : self._extract_email(text),
            "phone"          : self._extract_phone(text),
            "linkedin"       : self._extract_linkedin(text),
            "github"         : self._extract_github(text),
            "location"       : self._extract_location(text),
            "summary"        : self._extract_summary(sections, lines),
            "education"      : self._extract_education(sections, lines, text),
            "experience"     : self._extract_experience(sections, lines),
            "skills"         : self._extract_skills(text, sections),
            "projects"       : self._extract_projects(sections, lines),
            "certifications" : self._extract_certifications(sections, lines),
            "languages"      : self._extract_languages(sections, text),
            "total_years_exp": self._estimate_experience_years(text),
            "sections_found" : list(sections.keys()),
        }

    # ── Section Detector ───────────────────────────────────────────────────
    def _identify_sections(self, lines: List[str]) -> Dict[str, List[str]]:
        sections     : Dict[str, List[str]] = {}
        current      = "header"
        sections[current] = []

        for line in lines:
            lower = line.lower().strip().rstrip(':').strip()
            matched = None
            for section_name, keywords in SECTION_HEADERS.items():
                if lower in keywords or any(kw in lower for kw in keywords):
                    matched = section_name
                    break

            if matched and len(line) < 60:
                current = matched
                if current not in sections:
                    sections[current] = []
            else:
                sections[current].append(line)

        return sections

    # ── Field Extractors ───────────────────────────────────────────────────
    def _extract_name(self, lines: List[str], text: str) -> str:
        """Heuristic: name is typically the first non-empty, non-contact line."""
        name_pattern = re.compile(r'^[A-Z][a-z]+([\s\-][A-Z][a-z]+){1,3}$')
        for line in lines[:8]:
            line = line.strip()
            if name_pattern.match(line) and '@' not in line and len(line) < 50:
                return line
        return ""

    def _extract_email(self, text: str) -> str:
        m = re.search(r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}', text)
        return m.group(0) if m else ""

    def _extract_phone(self, text: str) -> str:
        patterns = [
            r'(\+?1?\s?[\-.]?\(?\d{3}\)?[\s\-.]?\d{3}[\s\-.]?\d{4})',
            r'(\+\d{1,3}[\s\-]?\d{3,4}[\s\-]?\d{3,4}[\s\-]?\d{3,4})',
            r'(\d{5}[\s\-]?\d{5,6})',
        ]
        for pat in patterns:
            m = re.search(pat, text)
            if m:
                return m.group(0).strip()
        return ""

    def _extract_linkedin(self, text: str) -> str:
        m = re.search(r'linkedin\.com/in/[\w\-]+', text, re.IGNORECASE)
        return m.group(0) if m else ""

    def _extract_github(self, text: str) -> str:
        m = re.search(r'github\.com/[\w\-]+', text, re.IGNORECASE)
        return m.group(0) if m else ""

    def _extract_location(self, text: str) -> str:
        patterns = [
            r'([A-Z][a-zA-Z\s]+,\s*[A-Z]{2,})',
            r'([A-Z][a-zA-Z\s]+,\s*[A-Z][a-zA-Z\s]+)',
        ]
        for pat in patterns:
            m = re.search(pat, text[:500])
            if m:
                loc = m.group(0).strip()
                if len(loc) < 60:
                    return loc
        return ""

    def _extract_summary(self, sections: Dict, lines: List[str]) -> str:
        for key in ("summary", "header"):
            if key in sections:
                text = " ".join(sections[key][:5])
                if len(text) > 30:
                    return text[:500]
        return ""

    def _extract_education(self, sections: Dict, lines: List[str], full_text: str) -> List[Dict]:
        edu_lines = sections.get("education", [])
        entries   = []
        degree_re = re.compile('|'.join(DEGREE_PATTERNS), re.IGNORECASE)
        year_re   = re.compile(r'\b(19|20)\d{2}\b')

        current: Dict[str, Any] = {}
        for line in edu_lines:
            if degree_re.search(line):
                if current:
                    entries.append(current)
                current = {"degree": line.strip(), "institution": "", "year": "", "gpa": ""}
            elif current:
                if not current["institution"] and len(line) > 3:
                    current["institution"] = line.strip()
                years = year_re.findall(line)
                if years and not current["year"]:
                    current["year"] = years[-1]
                gpa_m = re.search(r'gpa[\s:]+([0-9.]+)', line, re.IGNORECASE)
                if gpa_m:
                    current["gpa"] = gpa_m.group(1)

        if current:
            entries.append(current)
        return entries

    def _extract_experience(self, sections: Dict, lines: List[str]) -> List[Dict]:
        exp_lines = sections.get("experience", [])
        entries   = []
        date_re   = re.compile(
            r'(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|january|february|march|'
            r'april|june|july|august|september|october|november|december)'
            r'[\s,]*\d{4}', re.IGNORECASE
        )
        year_re = re.compile(r'\b(19|20)\d{2}(?:\s*[-–]\s*(?:present|(19|20)\d{2}))?\b')

        current: Dict[str, Any] = {}
        for line in exp_lines:
            has_date = date_re.search(line) or year_re.search(line)
            if has_date and len(line) < 100:
                if current:
                    entries.append(current)
                current = {
                    "title"      : "",
                    "company"    : "",
                    "duration"   : line.strip(),
                    "description": [],
                }
            elif current:
                if not current["title"] and len(line) > 2:
                    current["title"] = line.strip()
                elif not current["company"] and len(line) > 2:
                    current["company"] = line.strip()
                else:
                    current["description"].append(line.strip())

        if current:
            entries.append(current)

        # Join bullet descriptions
        for e in entries:
            e["description"] = " | ".join(e["description"][:5])

        return entries

    def _extract_skills(self, text: str, sections: Dict) -> Dict[str, List[str]]:
        lower_text   = text.lower()
        skills_text  = " ".join(sections.get("skills", [])).lower()
        combined     = lower_text + " " + skills_text

        technical = sorted([s for s in TECH_SKILLS if s in combined])
        soft      = sorted([s for s in SOFT_SKILLS if s in combined])

        # Also grab raw lines from skills section
        raw_skills = []
        for line in sections.get("skills", []):
            # Split on common delimiters
            parts = re.split(r'[,|•·/]', line)
            for p in parts:
                p = p.strip()
                if 2 < len(p) < 40:
                    raw_skills.append(p)

        return {
            "technical" : technical,
            "soft"      : soft,
            "raw"       : list(dict.fromkeys(raw_skills))[:30],  # dedup, max 30
        }

    def _extract_projects(self, sections: Dict, lines: List[str]) -> List[Dict]:
        proj_lines = sections.get("projects", [])
        projects   = []
        current: Dict[str, Any] = {}

        for line in proj_lines:
            if line.isupper() or (len(line) < 60 and not line.startswith('-')):
                if current:
                    projects.append(current)
                current = {"name": line.strip(), "description": "", "tech": []}
            elif current:
                current["description"] += " " + line.strip()
                techs = [t for t in TECH_SKILLS if t in line.lower()]
                current["tech"].extend(techs)

        if current:
            projects.append(current)
        return projects[:10]

    def _extract_certifications(self, sections: Dict, lines: List[str]) -> List[str]:
        cert_lines = sections.get("certifications", [])
        certs = []
        for line in cert_lines:
            if len(line) > 5:
                certs.append(line.strip())
        return certs[:15]

    def _extract_languages(self, sections: Dict, text: str) -> List[str]:
        lang_lines = sections.get("languages", [])
        common_languages = [
            "english", "spanish", "french", "german", "chinese", "mandarin",
            "arabic", "hindi", "urdu", "portuguese", "russian", "japanese",
            "korean", "italian", "dutch", "turkish", "persian", "bengali",
        ]
        found = []
        search_text = (" ".join(lang_lines) + " " + text[:1000]).lower()
        for lang in common_languages:
            if lang in search_text:
                found.append(lang.title())
        return found

    def _estimate_experience_years(self, text: str) -> int:
        """Rough heuristic: count distinct year ranges in the text."""
        year_re = re.compile(r'\b(20\d{2}|19\d{2})\b')
        years   = [int(y) for y in year_re.findall(text)]
        if not years:
            return 0
        years   = sorted(set(y for y in years if 1990 <= y <= 2030))
        if len(years) < 2:
            return 0
        return min(years[-1] - years[0], 30)
