#!/usr/bin/env python3
"""
cv_cli.py — Command-line interface for CV Analyzer

Usage:
    python cv_cli.py parse   resume.pdf
    python cv_cli.py score   resume.pdf  --jd job_description.txt
    python cv_cli.py rank    *.pdf       --jd job_description.txt  --report ranking.pdf
    python cv_cli.py report  resume.pdf  --jd job_description.txt  --out report.pdf
"""

import argparse
import glob
import json
import os
import sys
import textwrap

# Add backend to path when running from project root
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

from resume_parser     import ResumeParser
from resume_scorer     import ResumeScorer
from job_matcher       import JobMatcher
from report_generator  import generate_candidate_report, generate_batch_report

# ── Colour helpers (ANSI) ──────────────────────────────────────────────────
RESET  = "\033[0m"
BOLD   = "\033[1m"
DIM    = "\033[2m"
PURPLE = "\033[35m"
CYAN   = "\033[36m"
GREEN  = "\033[32m"
YELLOW = "\033[33m"
RED    = "\033[31m"

def c(text, *codes): return "".join(codes) + str(text) + RESET
def header(text):    print(f"\n{c('  ' + text, BOLD, PURPLE)}")
def section(text):   print(f"\n  {c(text, BOLD, CYAN)}")
def item(k, v):      print(f"    {c(k + ':', DIM)}  {v}")
def ok(text):        print(f"  {c('✓', GREEN, BOLD)} {text}")
def warn(text):      print(f"  {c('!', YELLOW, BOLD)} {text}")
def err(text):       print(f"  {c('✗', RED, BOLD)} {text}"); sys.exit(1)


BANNER = f"""
{c('╔══════════════════════════════════════╗', PURPLE, BOLD)}
{c('║', PURPLE, BOLD)}  {c('CV Analyzer', BOLD)} — AI Resume Screening  {c('║', PURPLE, BOLD)}
{c('╚══════════════════════════════════════╝', PURPLE, BOLD)}
"""


# ── Command: parse ─────────────────────────────────────────────────────────
def cmd_parse(args):
    parser = ResumeParser()
    for filepath in _expand_files(args.files):
        print(f"\n  Parsing  {c(os.path.basename(filepath), BOLD, CYAN)}")
        try:
            data = parser.parse(filepath)
        except Exception as e:
            err(str(e))

        section("Contact")
        item("Name",     data.get("name")     or "—")
        item("Email",    data.get("email")    or "—")
        item("Phone",    data.get("phone")    or "—")
        item("LinkedIn", data.get("linkedin") or "—")
        item("GitHub",   data.get("github")   or "—")
        item("Location", data.get("location") or "—")

        section("Skills")
        tech = data.get("skills", {}).get("technical", [])
        soft = data.get("skills", {}).get("soft", [])
        item("Technical", ", ".join(tech) or "—")
        item("Soft",      ", ".join(soft) or "—")

        section("Experience")
        for exp in data.get("experience", []):
            print(f"    {c('•', CYAN)} {exp.get('title','—')}  @  {exp.get('company','—')}  [{exp.get('duration','')}]")

        section("Education")
        for edu in data.get("education", []):
            print(f"    {c('•', CYAN)} {edu.get('degree','—')}  —  {edu.get('institution','')}")

        item("Pages", data.get("page_count", 1))
        item("Words", data.get("word_count", 0))
        item("Est. Experience", f"{data.get('total_years_exp', 0)} years")

        if args.json:
            out_path = filepath.rsplit('.', 1)[0] + "_parsed.json"
            with open(out_path, "w") as f:
                cleaned = {k: v for k, v in data.items() if k != "raw_text"}
                json.dump(cleaned, f, indent=2)
            ok(f"JSON saved → {out_path}")


# ── Command: score ─────────────────────────────────────────────────────────
def cmd_score(args):
    parser = ResumeParser()
    scorer = ResumeScorer()
    jd     = _read_jd(args.jd)

    for filepath in _expand_files(args.files):
        print(f"\n  Scoring  {c(os.path.basename(filepath), BOLD, CYAN)}")
        try:
            resume = parser.parse(filepath)
        except Exception as e:
            err(str(e))

        criteria = {
            "min_years_experience": args.min_years,
            "min_degree"          : args.min_degree or "",
        }
        result = scorer.score(resume, jd, criteria)

        total = result["total_score"]
        grade = result["grade"]
        rec   = result["recommendation"]

        grade_color = GREEN if total >= 70 else YELLOW if total >= 50 else RED
        print(f"\n    {c(f'{total:.1f}/100', BOLD, grade_color)}  Grade: {c(grade, BOLD)}  {c(rec, DIM)}")

        section("Breakdown")
        for sub in result["breakdown"].values():
            bar_len = int(sub["score"] / 5)
            bar = c("█" * bar_len, GREEN if sub["score"] >= 70 else YELLOW if sub["score"] >= 45 else RED)
            print(f"    {sub['label']:18s}  {sub['score']:5.1f}  {bar}")

        section("Strengths")
        for s in result.get("strengths", []):
            ok(s)

        section("Weaknesses")
        for w in result.get("weaknesses", []):
            warn(w)

        if args.report:
            out_path = args.report
            generate_candidate_report(resume, result, out_path)
            ok(f"PDF report saved → {out_path}")


# ── Command: rank ──────────────────────────────────────────────────────────
def cmd_rank(args):
    parser = ResumeParser()
    scorer = ResumeScorer()
    jd     = _read_jd(args.jd)
    files  = _expand_files(args.files)

    if not files:
        err("No files found.")

    header(f"Ranking {len(files)} candidates…")
    resumes = []
    ranked  = []

    for fp in files:
        name = os.path.basename(fp)
        try:
            resume = parser.parse(fp)
            resume["filename"] = name
            resumes.append(resume)
            result = scorer.score(resume, jd)
            ranked.append({
                "filename"  : name,
                "name"      : resume.get("name", "—"),
                "email"     : resume.get("email", ""),
                "score"     : result["total_score"],
                "grade"     : result["grade"],
                "breakdown" : result["breakdown"],
                "strengths" : result["strengths"],
                "weaknesses": result["weaknesses"],
                "recommendation": result["recommendation"],
            })
            ok(f"Parsed: {name}")
        except Exception as e:
            warn(f"Skipped {name}: {e}")

    ranked.sort(key=lambda x: x["score"], reverse=True)
    for i, r in enumerate(ranked):
        r["rank"] = i + 1

    section("Rankings")
    medal = {1: "🥇", 2: "🥈", 3: "🥉"}
    for r in ranked:
        m = medal.get(r["rank"], f"#{r['rank']:2d}")
        score_color = GREEN if r["score"] >= 70 else YELLOW if r["score"] >= 50 else RED
        print(f"  {m}  {c(r['name'] or r['filename'], BOLD):30s}  {c(f\"{r['score']:.1f}\", score_color, BOLD):>8s}/100  {r['grade']:3s}  {r['recommendation']}")

    if args.report:
        generate_batch_report(ranked, jd, args.report)
        ok(f"\nPDF ranking report saved → {args.report}")

    if args.json:
        out = args.json
        with open(out, "w") as f:
            json.dump(ranked, f, indent=2)
        ok(f"JSON saved → {out}")


# ── Command: report ────────────────────────────────────────────────────────
def cmd_report(args):
    parser = ResumeParser()
    scorer = ResumeScorer()
    jd     = _read_jd(args.jd)

    for filepath in _expand_files(args.files):
        name = os.path.basename(filepath)
        print(f"\n  Generating report for  {c(name, BOLD, CYAN)}")
        try:
            resume = parser.parse(filepath)
            result = scorer.score(resume, jd)
            out = args.out or filepath.rsplit(".", 1)[0] + "_report.pdf"
            generate_candidate_report(resume, result, out)
            ok(f"Report saved → {c(out, BOLD)}")
        except Exception as e:
            err(str(e))


# ── Helpers ────────────────────────────────────────────────────────────────
def _expand_files(file_args):
    files = []
    for pattern in file_args:
        expanded = glob.glob(pattern)
        files.extend(expanded if expanded else [pattern])
    return [f for f in files if os.path.isfile(f)]


def _read_jd(jd_arg):
    if not jd_arg:
        return ""
    if os.path.isfile(jd_arg):
        with open(jd_arg) as f:
            return f.read()
    return jd_arg   # treat as inline text


# ── CLI setup ──────────────────────────────────────────────────────────────
def main():
    print(BANNER)

    p = argparse.ArgumentParser(
        prog="cv_cli",
        description="AI-powered resume screening from the command line",
    )
    sub = p.add_subparsers(dest="command", required=True)

    # parse
    p_parse = sub.add_parser("parse", help="Extract structured data from resume(s)")
    p_parse.add_argument("files", nargs="+", help="Resume files (PDF, DOCX, TXT)")
    p_parse.add_argument("--json", action="store_true", help="Save parsed data as JSON")

    # score
    p_score = sub.add_parser("score", help="Score resume(s) against a job description")
    p_score.add_argument("files", nargs="+", help="Resume files")
    p_score.add_argument("--jd",         default="",  help="Job description file or inline text")
    p_score.add_argument("--min-years",  type=int, default=0, dest="min_years",  help="Minimum years experience")
    p_score.add_argument("--min-degree", default="",           dest="min_degree", help="Minimum degree (bachelor/master/phd)")
    p_score.add_argument("--report",     default="",           help="Save PDF report to this path")

    # rank
    p_rank = sub.add_parser("rank", help="Rank multiple resumes against a job description")
    p_rank.add_argument("files", nargs="+", help="Resume files (supports globs: *.pdf)")
    p_rank.add_argument("--jd",     default="", help="Job description file or inline text")
    p_rank.add_argument("--report", default="", help="Save PDF ranking report")
    p_rank.add_argument("--json",   default="", help="Save rankings as JSON")

    # report
    p_report = sub.add_parser("report", help="Generate a PDF report for resume(s)")
    p_report.add_argument("files", nargs="+", help="Resume files")
    p_report.add_argument("--jd",  default="", help="Job description file or inline text")
    p_report.add_argument("--out", default="", help="Output PDF path")

    args = p.parse_args()
    {
        "parse" : cmd_parse,
        "score" : cmd_score,
        "rank"  : cmd_rank,
        "report": cmd_report,
    }[args.command](args)


if __name__ == "__main__":
    main()
