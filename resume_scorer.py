"""
Resume Scorer — scores a parsed resume against a job description.
Uses keyword matching + weighted rubric (no external AI dependency needed).
"""

import re
from typing import Dict, Any, List


class ResumeScorer:
    """
    Scoring rubric (weights total = 100):
        completeness   – 20 pts   (how complete the resume is)
        skills_match   – 35 pts   (skill overlap with job description)
        experience     – 20 pts   (years and role relevance)
        education      – 15 pts   (degree level)
        presentation   – 10 pts   (formatting signals, contact info)
    """

    DEGREE_LEVELS = {
        "phd": 5, "doctorate": 5, "ph.d": 5,
        "master": 4, "mba": 4, "m.s": 4, "m.b.a": 4, "msc": 4,
        "bachelor": 3, "b.s": 3, "b.a": 3, "b.e": 3, "bsc": 3,
        "associate": 2,
        "diploma": 1, "certificate": 1,
    }

    # ── Public API ─────────────────────────────────────────────────────────
    def score(
        self,
        resume   : Dict[str, Any],
        job_desc : str = "",
        criteria : Dict[str, Any] = None,
    ) -> Dict[str, Any]:

        criteria = criteria or {}
        jd_lower = job_desc.lower()
        jd_words = set(re.findall(r'\b\w+\b', jd_lower))

        completeness  = self._score_completeness(resume)
        skills_match  = self._score_skills(resume, jd_lower, jd_words)
        experience    = self._score_experience(resume, jd_lower, criteria)
        education     = self._score_education(resume, criteria)
        presentation  = self._score_presentation(resume)

        raw = (
            completeness["score"] * 0.20 +
            skills_match["score"]  * 0.35 +
            experience["score"]    * 0.20 +
            education["score"]     * 0.15 +
            presentation["score"]  * 0.10
        )
        total = round(min(raw, 100), 1)

        strengths, weaknesses = self._identify_sw(
            completeness, skills_match, experience, education, presentation
        )

        grade = self._grade(total)

        return {
            "total_score" : total,
            "grade"       : grade,
            "breakdown"   : {
                "completeness" : completeness,
                "skills_match" : skills_match,
                "experience"   : experience,
                "education"    : education,
                "presentation" : presentation,
            },
            "strengths"  : strengths,
            "weaknesses" : weaknesses,
            "recommendation": self._recommend(total),
        }

    # ── Subscores ──────────────────────────────────────────────────────────
    def _score_completeness(self, r: Dict) -> Dict:
        checks = {
            "name"           : bool(r.get("name")),
            "email"          : bool(r.get("email")),
            "phone"          : bool(r.get("phone")),
            "summary"        : bool(r.get("summary")),
            "education"      : bool(r.get("education")),
            "experience"     : bool(r.get("experience")),
            "skills"         : bool(r.get("skills", {}).get("technical") or r.get("skills", {}).get("raw")),
            "linkedin"       : bool(r.get("linkedin")),
        }
        passed = sum(checks.values())
        score  = round((passed / len(checks)) * 100, 1)
        return {"score": score, "detail": checks, "label": "Completeness"}

    def _score_skills(self, r: Dict, jd_lower: str, jd_words: set) -> Dict:
        if not jd_lower:
            # No JD: score based on breadth
            all_skills = (
                r.get("skills", {}).get("technical", []) +
                r.get("skills", {}).get("soft", []) +
                r.get("skills", {}).get("raw", [])
            )
            score = min(len(set(all_skills)) * 5, 100)
            return {"score": score, "matched": all_skills[:10], "total_in_jd": 0, "label": "Skills"}

        all_skills = (
            r.get("skills", {}).get("technical", []) +
            r.get("skills", {}).get("soft", [])
        )
        # Also extract skill-like tokens from raw_text
        raw_text_lower = r.get("raw_text", "").lower()

        matched = []
        for skill in all_skills:
            if skill.lower() in jd_lower:
                matched.append(skill)

        # Count JD skill terms that appear in resume
        jd_skill_terms = [w for w in jd_words if len(w) > 3]
        resume_words   = set(re.findall(r'\b\w+\b', raw_text_lower))
        overlap = [w for w in jd_skill_terms if w in resume_words]

        overlap_ratio = len(overlap) / max(len(jd_skill_terms), 1)
        score = round(min(overlap_ratio * 200, 100), 1)   # generous scaling

        return {
            "score"      : score,
            "matched"    : matched[:15],
            "total_in_jd": len(jd_skill_terms),
            "overlap"    : len(overlap),
            "label"      : "Skills Match",
        }

    def _score_experience(self, r: Dict, jd_lower: str, criteria: Dict) -> Dict:
        years     = r.get("total_years_exp", 0)
        req_years = criteria.get("min_years_experience", 0)
        exp_list  = r.get("experience", [])

        # Years score (0-60)
        if req_years > 0:
            year_score = min((years / req_years) * 60, 60)
        else:
            year_score = min(years * 6, 60)

        # Relevance score (0-40): job titles / company mentions in JD
        relevance = 0
        if jd_lower:
            for exp in exp_list:
                title = exp.get("title", "").lower()
                if title and any(word in jd_lower for word in title.split()):
                    relevance += 10
        relevance = min(relevance, 40)

        score = round(year_score + relevance, 1)
        return {
            "score"         : score,
            "years_detected": years,
            "roles_count"   : len(exp_list),
            "label"         : "Experience",
        }

    def _score_education(self, r: Dict, criteria: Dict) -> Dict:
        edu_list    = r.get("education", [])
        req_degree  = criteria.get("min_degree", "").lower()
        best_level  = 0
        best_degree = ""

        for edu in edu_list:
            deg_text = edu.get("degree", "").lower()
            for keyword, level in self.DEGREE_LEVELS.items():
                if keyword in deg_text and level > best_level:
                    best_level  = level
                    best_degree = edu.get("degree", "")

        # Map level to score
        level_scores = {0: 30, 1: 50, 2: 60, 3: 75, 4: 90, 5: 100}
        score = level_scores.get(best_level, 30)

        if req_degree:
            req_level = next(
                (v for k, v in self.DEGREE_LEVELS.items() if k in req_degree), 0
            )
            if best_level < req_level:
                score = max(score - 20, 0)

        return {
            "score"       : score,
            "best_degree" : best_degree,
            "level"       : best_level,
            "label"       : "Education",
        }

    def _score_presentation(self, r: Dict) -> Dict:
        checks = {
            "has_email"      : bool(r.get("email")),
            "has_phone"      : bool(r.get("phone")),
            "has_linkedin"   : bool(r.get("linkedin")),
            "has_github"     : bool(r.get("github")),
            "reasonable_length": 200 < r.get("word_count", 0) < 2000,
            "has_summary"    : bool(r.get("summary")),
            "multiple_sections": len(r.get("sections_found", [])) >= 3,
        }
        score = round((sum(checks.values()) / len(checks)) * 100, 1)
        return {"score": score, "detail": checks, "label": "Presentation"}

    # ── Helpers ────────────────────────────────────────────────────────────
    def _identify_sw(self, *subscores) -> tuple:
        strengths  = []
        weaknesses = []
        for s in subscores:
            label = s["label"]
            score = s["score"]
            if score >= 75:
                strengths.append(f"{label} ({score:.0f}/100)")
            elif score < 50:
                weaknesses.append(f"{label} ({score:.0f}/100)")
        return strengths, weaknesses

    def _grade(self, score: float) -> str:
        if score >= 90: return "A+"
        if score >= 80: return "A"
        if score >= 70: return "B+"
        if score >= 60: return "B"
        if score >= 50: return "C"
        if score >= 40: return "D"
        return "F"

    def _recommend(self, score: float) -> str:
        if score >= 80: return "Strong Candidate — Recommend Interview"
        if score >= 65: return "Good Candidate — Consider for Interview"
        if score >= 50: return "Average Candidate — Further Review Needed"
        if score >= 35: return "Below Average — Not Recommended"
        return "Poor Match — Reject"
