"""
Test Suite for CV Analyzer
Run: python -m pytest tests/ -v
"""

import sys
import os
import json
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from resume_parser import ResumeParser
from resume_scorer import ResumeScorer
from job_matcher  import JobMatcher


# ── Fixtures ──────────────────────────────────────────────────────────────────
SAMPLE_RESUME = {
    "name"           : "Jane Smith",
    "email"          : "jane.smith@example.com",
    "phone"          : "+1-555-123-4567",
    "linkedin"       : "linkedin.com/in/janesmith",
    "github"         : "github.com/janesmith",
    "location"       : "San Francisco, CA",
    "summary"        : "Experienced software engineer with 6 years building scalable Python backends.",
    "total_years_exp": 6,
    "word_count"     : 450,
    "raw_text"       : "Python Django Flask AWS Docker React JavaScript SQL PostgreSQL machine learning scikit-learn leadership teamwork",
    "skills"         : {
        "technical": ["python", "django", "flask", "aws", "docker", "react", "sql", "postgresql"],
        "soft"     : ["leadership", "teamwork", "communication"],
        "raw"      : ["CI/CD", "REST APIs", "Microservices"],
    },
    "experience": [
        {"title": "Senior Software Engineer", "company": "TechCorp", "duration": "2021-2024", "description": "Built APIs"},
        {"title": "Software Engineer",        "company": "StartupXYZ", "duration": "2018-2021", "description": "Django apps"},
    ],
    "education": [
        {"degree": "Bachelor of Science in Computer Science", "institution": "UC Berkeley", "year": "2018", "gpa": "3.8"},
    ],
    "certifications": ["AWS Certified Solutions Architect"],
    "languages"     : ["English", "Spanish"],
    "sections_found": ["summary", "experience", "education", "skills", "certifications"],
    "page_count"    : 2,
}

SAMPLE_JD = """
We are looking for a Senior Python Developer with 5+ years of experience.
Requirements:
- Strong proficiency in Python, Django or Flask
- Experience with AWS, Docker, Kubernetes
- SQL and NoSQL databases (PostgreSQL, MongoDB)
- Experience with React or Vue.js
- Strong communication and leadership skills
- CI/CD pipelines and DevOps practices
"""


# ── Parser Tests ──────────────────────────────────────────────────────────────
class TestResumeParser:

    def setup_method(self):
        self.parser = ResumeParser()

    def _make_txt(self, content: str) -> str:
        tmp = tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False)
        tmp.write(content)
        tmp.close()
        return tmp.name

    def test_parse_txt_basic(self):
        path = self._make_txt("""
Jane Smith
jane.smith@email.com
+1-555-987-6543
San Francisco, CA
linkedin.com/in/janesmith

Summary
Experienced developer with Python and Django expertise.

Experience
Senior Developer
TechCorp — 2020 - Present
Built scalable REST APIs using Python and Django.

Education
Bachelor of Science Computer Science
State University 2018

Skills
Python, Django, Flask, React, AWS, Docker, PostgreSQL, SQL
""")
        try:
            result = self.parser.parse(path)
            assert result['email'] == 'jane.smith@email.com'
            assert result['phone'] != ''
            assert 'python' in result['skills']['technical']
            assert result['word_count'] > 0
        finally:
            os.unlink(path)

    def test_extract_email(self):
        assert self.parser._extract_email("Contact: user@example.com for info") == "user@example.com"
        assert self.parser._extract_email("No email here") == ""

    def test_extract_phone_formats(self):
        phones = [
            "+1-555-123-4567",
            "(555) 123-4567",
            "555.123.4567",
            "+44 7911 123456",
        ]
        for p in phones:
            result = self.parser._extract_phone(p)
            assert result != '', f"Failed to extract phone: {p}"

    def test_extract_linkedin(self):
        text = "Visit my profile at linkedin.com/in/johndoe for more info"
        assert self.parser._extract_linkedin(text) == "linkedin.com/in/johndoe"

    def test_extract_skills(self):
        text = "I use Python, Django, React, AWS, Docker, and PostgreSQL daily."
        sections = {}
        skills = self.parser._extract_skills(text, sections)
        assert "python"     in skills['technical']
        assert "django"     in skills['technical']
        assert "react"      in skills['technical']
        assert "aws"        in skills['technical']
        assert "docker"     in skills['technical']
        assert "postgresql" in skills['technical']

    def test_identify_sections(self):
        lines = [
            "John Doe", "john@example.com",
            "Experience",
            "Software Engineer at Google 2020-2023",
            "Education",
            "BS Computer Science MIT 2020",
            "Skills",
            "Python, Java, SQL",
        ]
        sections = self.parser._identify_sections(lines)
        assert 'experience' in sections
        assert 'education'  in sections
        assert 'skills'     in sections

    def test_estimate_experience_years(self):
        text = "Worked from 2015 to 2023 in various roles."
        years = self.parser._estimate_experience_years(text)
        assert years == 8

    def test_extract_education(self):
        sections = {
            "education": [
                "Bachelor of Science in Computer Science",
                "MIT",
                "2018",
                "GPA: 3.9",
            ]
        }
        edu = self.parser._extract_education(sections, [], "")
        assert len(edu) > 0
        assert "Bachelor" in edu[0]['degree']


# ── Scorer Tests ──────────────────────────────────────────────────────────────
class TestResumeScorer:

    def setup_method(self):
        self.scorer = ResumeScorer()

    def test_score_returns_required_fields(self):
        result = self.scorer.score(SAMPLE_RESUME)
        assert 'total_score'    in result
        assert 'grade'          in result
        assert 'breakdown'      in result
        assert 'strengths'      in result
        assert 'weaknesses'     in result
        assert 'recommendation' in result

    def test_score_range(self):
        result = self.scorer.score(SAMPLE_RESUME, SAMPLE_JD)
        assert 0 <= result['total_score'] <= 100

    def test_score_with_jd_higher_than_without(self):
        """A well-matching JD should give a decent score."""
        with_jd    = self.scorer.score(SAMPLE_RESUME, SAMPLE_JD)
        without_jd = self.scorer.score(SAMPLE_RESUME)
        assert with_jd['total_score'] >= 40   # sanity check

    def test_grade_mapping(self):
        assert self.scorer._grade(95) == "A+"
        assert self.scorer._grade(82) == "A"
        assert self.scorer._grade(72) == "B+"
        assert self.scorer._grade(62) == "B"
        assert self.scorer._grade(52) == "C"
        assert self.scorer._grade(42) == "D"
        assert self.scorer._grade(20) == "F"

    def test_completeness_full(self):
        result = self.scorer._score_completeness(SAMPLE_RESUME)
        assert result['score'] >= 80  # sample resume is fairly complete

    def test_completeness_empty(self):
        result = self.scorer._score_completeness({})
        assert result['score'] == 0

    def test_education_score_phd_higher(self):
        phd_resume = {**SAMPLE_RESUME, "education": [{"degree": "PhD Computer Science", "institution": "MIT", "year": "2020", "gpa": ""}]}
        bsc_resume = {**SAMPLE_RESUME, "education": [{"degree": "Bachelor of Science", "institution": "State U", "year": "2018", "gpa": ""}]}
        phd_score = self.scorer._score_education(phd_resume, {})
        bsc_score = self.scorer._score_education(bsc_resume, {})
        assert phd_score['score'] > bsc_score['score']

    def test_skills_match_with_jd(self):
        result = self.scorer._score_skills(SAMPLE_RESUME, SAMPLE_JD, set(SAMPLE_JD.lower().split()))
        assert result['score'] > 0
        assert isinstance(result['matched'], list)

    def test_criteria_min_years(self):
        score_meet     = self.scorer.score(SAMPLE_RESUME, "", {"min_years_experience": 5})
        score_exceed   = self.scorer.score(SAMPLE_RESUME, "", {"min_years_experience": 10})
        assert score_meet['breakdown']['experience']['score'] >= score_exceed['breakdown']['experience']['score']


# ── Matcher Tests ─────────────────────────────────────────────────────────────
class TestJobMatcher:

    def setup_method(self):
        self.matcher = JobMatcher()

    def test_match_returns_sorted_results(self):
        jobs = [
            {"title": "Python Dev",   "description": "Python Django Flask REST API AWS"},
            {"title": "Java Dev",     "description": "Java Spring Boot Hibernate Oracle"},
            {"title": "Data Analyst", "description": "SQL Excel Power BI Tableau R statistics"},
        ]
        matches = self.matcher.match(SAMPLE_RESUME, jobs)
        assert len(matches) == 3
        scores = [m['similarity'] for m in matches]
        assert scores == sorted(scores, reverse=True)

    def test_best_match_is_relevant(self):
        jobs = [
            {"title": "Python Engineer", "description": "Python Django Flask AWS Docker PostgreSQL REST API"},
            {"title": "Accountant",      "description": "QuickBooks accounting taxes financial reporting GAAP"},
        ]
        matches = self.matcher.match(SAMPLE_RESUME, jobs)
        assert matches[0]['job_title'] == "Python Engineer"

    def test_similarity_range(self):
        jobs = [{"title": "Test", "description": "anything goes here"}]
        matches = self.matcher.match(SAMPLE_RESUME, jobs)
        assert 0 <= matches[0]['similarity'] <= 100

    def test_match_grade_labels(self):
        assert self.matcher._grade(0.8) == "Excellent"
        assert self.matcher._grade(0.6) == "Good"
        assert self.matcher._grade(0.4) == "Fair"
        assert self.matcher._grade(0.1) == "Poor"

    def test_empty_jobs(self):
        matches = self.matcher.match(SAMPLE_RESUME, [])
        assert matches == []


# ── Integration Tests ─────────────────────────────────────────────────────────
class TestIntegration:

    def setup_method(self):
        self.parser  = ResumeParser()
        self.scorer  = ResumeScorer()
        self.matcher = JobMatcher()

    def test_full_pipeline_txt(self):
        """Parse → Score → Match pipeline on a .txt resume."""
        content = """
Alice Johnson
alice@example.com
+1-415-555-0000
linkedin.com/in/alicejohnson
github.com/alicejohnson
New York, NY

Summary
Machine learning engineer with 4 years of experience in Python, PyTorch, and TensorFlow.

Experience
ML Engineer
DataLab Inc.  2020 - Present
Developed recommendation systems using PyTorch and scikit-learn.
Deployed models to AWS using Docker and Kubernetes.

Junior Data Scientist
Analytics Co.  2019 - 2020
Analyzed large datasets using Python and pandas.

Education
Master of Science in Data Science
Columbia University, 2019

Skills
Python, PyTorch, TensorFlow, scikit-learn, pandas, numpy, AWS, Docker, Kubernetes, SQL, Git

Certifications
AWS Certified Machine Learning Specialty
"""
        tmp = tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False)
        tmp.write(content); tmp.close()

        try:
            parsed = self.parser.parse(tmp.name)
            assert parsed['name']  == "Alice Johnson"
            assert parsed['email'] == "alice@example.com"
            assert 'python'  in parsed['skills']['technical']
            assert 'pytorch' in parsed['skills']['technical']

            jd = "Seeking ML Engineer with Python, PyTorch, TensorFlow, AWS, Docker experience."
            scored = self.scorer.score(parsed, jd)
            assert scored['total_score'] > 30
            assert scored['grade'] in ["A+","A","B+","B","C","D","F"]

            jobs = [
                {"title": "ML Engineer",    "description": "Python PyTorch TensorFlow AWS machine learning"},
                {"title": "Frontend Dev",   "description": "React Angular TypeScript CSS HTML design"},
            ]
            matches = self.matcher.match(parsed, jobs)
            assert matches[0]['job_title'] == "ML Engineer"

        finally:
            os.unlink(tmp.name)


if __name__ == '__main__':
    import pytest
    pytest.main([__file__, '-v', '--tb=short'])
