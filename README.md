# 🎯 CV Analyzer — AI-Based Resume Screening Software

A complete end-to-end AI-powered resume screening system. Upload resumes (PDF, DOCX, TXT), extract structured data using **PyMuPDF**, score candidates against job descriptions, and rank multiple applicants — all through a polished web interface.

---

## ✨ Features

| Feature | Description |
|--------|-------------|
| 📄 **Resume Parsing** | Extracts name, email, phone, LinkedIn, GitHub, skills, experience, education, certifications |
| 🔍 **PDF Extraction** | Uses PyMuPDF (`fitz`) for high-fidelity text extraction from PDFs |
| ⭐ **AI Scoring** | Weighted rubric scoring across completeness, skills match, experience, education, and presentation |
| 📊 **Bulk Ranking** | Upload multiple CVs and rank all candidates by score |
| 🎯 **Job Matching** | TF-IDF cosine similarity matching against multiple job descriptions |
| 🖥️ **Beautiful UI** | Polished dark-themed frontend — no React needed, pure HTML/CSS/JS |

---

## 📁 Project Structure

```
cv-analyzer/
├── backend/
│   ├── app.py              # Flask REST API
│   ├── resume_parser.py    # Core parsing engine (PyMuPDF, regex, NLP)
│   ├── resume_scorer.py    # Weighted scoring rubric
│   └── job_matcher.py      # TF-IDF cosine similarity matcher
├── frontend/
│   └── index.html          # Complete single-page web app
├── tests/
│   └── test_cv_analyzer.py # Full test suite (pytest)
├── sample_resumes/
│   └── john_doe_sample.txt # Sample resume for testing
├── requirements.txt
└── README.md
```

---

## 🚀 Quick Start

### 1. Clone the Repository
```bash
git clone https://github.com/YOUR_USERNAME/cv-analyzer.git
cd cv-analyzer
```

### 2. Create Virtual Environment
```bash
python -m venv venv

# On Windows:
venv\Scripts\activate

# On Mac/Linux:
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the App
```bash
cd backend
python app.py
```

Open your browser at **http://localhost:5000** 🎉

---

## 📡 API Reference

### `POST /api/upload`
Upload and parse a single resume.

**Request:** `multipart/form-data` with `file` field (PDF, DOCX, TXT)

**Response:**
```json
{
  "success": true,
  "data": {
    "name": "Jane Smith",
    "email": "jane@example.com",
    "phone": "+1-555-123-4567",
    "linkedin": "linkedin.com/in/janesmith",
    "github": "github.com/janesmith",
    "location": "San Francisco, CA",
    "total_years_exp": 6,
    "skills": {
      "technical": ["python", "django", "react", "aws"],
      "soft": ["leadership", "communication"],
      "raw": ["REST APIs", "Microservices"]
    },
    "experience": [...],
    "education": [...],
    "certifications": [...]
  }
}
```

---

### `POST /api/upload-bulk`
Upload multiple resumes at once.

**Request:** `multipart/form-data` with multiple `files` fields

---

### `POST /api/score`
Score a parsed resume against a job description.

**Request Body:**
```json
{
  "resume": { ...parsed resume object... },
  "job_description": "Looking for Python developer with 5+ years...",
  "criteria": {
    "min_years_experience": 3,
    "min_degree": "bachelor"
  }
}
```

**Response:**
```json
{
  "success": true,
  "score": {
    "total_score": 78.4,
    "grade": "B+",
    "recommendation": "Good Candidate — Consider for Interview",
    "breakdown": {
      "completeness":  { "score": 87.5, "label": "Completeness" },
      "skills_match":  { "score": 82.0, "label": "Skills Match", "matched": [...] },
      "experience":    { "score": 75.0, "label": "Experience", "years_detected": 6 },
      "education":     { "score": 75.0, "label": "Education" },
      "presentation":  { "score": 85.7, "label": "Presentation" }
    },
    "strengths":  ["Completeness (88/100)", "Skills Match (82/100)"],
    "weaknesses": []
  }
}
```

---

### `POST /api/batch-score`
Score and rank multiple resumes against one job description.

**Request Body:**
```json
{
  "resumes": [ ...array of parsed resume objects... ],
  "job_description": "...",
  "criteria": {}
}
```

---

### `POST /api/match`
Match a resume against multiple job descriptions.

**Request Body:**
```json
{
  "resume": { ...parsed resume... },
  "jobs": [
    { "title": "Senior Python Dev", "description": "..." },
    { "title": "Data Scientist",    "description": "..." }
  ]
}
```

---

## 🧪 Running Tests

```bash
# From project root
pip install pytest
python -m pytest tests/ -v
```

Expected output:
```
tests/test_cv_analyzer.py::TestResumeParser::test_extract_email          PASSED
tests/test_cv_analyzer.py::TestResumeParser::test_extract_phone_formats  PASSED
tests/test_cv_analyzer.py::TestResumeParser::test_extract_skills         PASSED
tests/test_cv_analyzer.py::TestResumeScorer::test_score_range            PASSED
tests/test_cv_analyzer.py::TestJobMatcher::test_best_match_is_relevant   PASSED
tests/test_cv_analyzer.py::TestIntegration::test_full_pipeline_txt       PASSED
... (20+ tests)
```

---

## 🏗️ How It Works

### Parsing Pipeline
```
Resume File (PDF/DOCX/TXT)
        │
        ▼
 Text Extraction
  PyMuPDF for PDF ──► Raw Text
  python-docx for DOCX
  Built-in for TXT
        │
        ▼
 Section Detection
  Regex header matching ──► {experience:[], education:[], skills:[], ...}
        │
        ▼
 Field Extraction
  Name / Email / Phone / LinkedIn / GitHub / Location
  Skills (technical + soft from curated databases)
  Experience (company, title, duration, bullet points)
  Education (degree level, institution, year, GPA)
  Certifications / Languages / Projects
        │
        ▼
 Structured JSON Output
```

### Scoring Rubric

| Component | Weight | Description |
|-----------|--------|-------------|
| Completeness | 20% | How many key fields are present |
| Skills Match | 35% | Keyword overlap with job description (TF-IDF) |
| Experience | 20% | Years of experience + role title relevance |
| Education | 15% | Degree level mapping |
| Presentation | 10% | Contact info, length, sections |

### Matching Algorithm
Uses **TF-IDF weighted cosine similarity** between resume text and each job description. No external API needed — runs fully offline.

---

## 🔧 Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| `MAX_CONTENT_LENGTH` | 16 MB | Max upload file size |
| `UPLOAD_FOLDER` | `../uploads/` | Where files are saved |
| `ALLOWED_EXTENSIONS` | pdf, docx, doc, txt | Supported file types |

---

## 🛠️ Tech Stack

- **Backend:** Python 3.10+, Flask, Flask-CORS
- **PDF Parsing:** PyMuPDF (`fitz`)
- **DOCX Parsing:** python-docx
- **NLP:** Regex-based + curated skill databases
- **Matching:** TF-IDF cosine similarity (pure Python, no sklearn needed)
- **Frontend:** Vanilla HTML/CSS/JS (zero dependencies, dark theme)
- **Testing:** pytest

---

## 📝 License

MIT License — free to use and modify.

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Commit changes: `git commit -m 'Add your feature'`
4. Push to branch: `git push origin feature/your-feature`
5. Open a Pull Request

---

Made with ❤️ — AI-powered resume screening for modern hiring teams.
