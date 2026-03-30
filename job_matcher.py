"""
Job Matcher — matches a parsed resume against multiple job descriptions.
Uses TF-IDF style cosine similarity.
"""

import re
import math
from typing import Dict, Any, List


def tokenize(text: str) -> List[str]:
    return re.findall(r'\b[a-z]{3,}\b', text.lower())


def tf_idf_vector(tokens: List[str], idf: Dict[str, float]) -> Dict[str, float]:
    from collections import Counter
    counts = Counter(tokens)
    total  = len(tokens) or 1
    return {t: (c / total) * idf.get(t, 1.0) for t, c in counts.items()}


def cosine_sim(a: Dict[str, float], b: Dict[str, float]) -> float:
    keys = set(a) & set(b)
    dot  = sum(a[k] * b[k] for k in keys)
    norm_a = math.sqrt(sum(v * v for v in a.values()))
    norm_b = math.sqrt(sum(v * v for v in b.values()))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


class JobMatcher:

    def match(self, resume: Dict[str, Any], jobs: List[Dict[str, str]]) -> List[Dict]:
        resume_text = resume.get("raw_text", "")
        resume_tokens = tokenize(resume_text)

        # Build IDF from all documents
        all_docs   = [resume_tokens] + [tokenize(j.get("description", "")) for j in jobs]
        df         = {}
        N          = len(all_docs)
        for doc in all_docs:
            for tok in set(doc):
                df[tok] = df.get(tok, 0) + 1
        idf = {t: math.log(N / df[t]) + 1 for t in df}

        resume_vec = tf_idf_vector(resume_tokens, idf)
        results    = []

        for job in jobs:
            jd_tokens  = tokenize(job.get("description", ""))
            jd_vec     = tf_idf_vector(jd_tokens, idf)
            similarity = cosine_sim(resume_vec, jd_vec)

            # Keyword overlap
            resume_skills = set(
                resume.get("skills", {}).get("technical", []) +
                resume.get("skills", {}).get("soft", [])
            )
            jd_lower   = job.get("description", "").lower()
            matched_kw = [s for s in resume_skills if s in jd_lower]

            results.append({
                "job_title"      : job.get("title", "Unknown"),
                "similarity"     : round(similarity * 100, 1),
                "matched_keywords": matched_kw[:10],
                "match_grade"    : self._grade(similarity),
            })

        results.sort(key=lambda x: x["similarity"], reverse=True)
        return results

    def _grade(self, sim: float) -> str:
        if sim >= 0.7: return "Excellent"
        if sim >= 0.5: return "Good"
        if sim >= 0.3: return "Fair"
        return "Poor"
