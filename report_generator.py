"""
report_generator.py — Generates a professional PDF screening report
using ReportLab for a single candidate or a ranked batch.
"""

import os
from datetime import datetime
from typing import Dict, Any, List

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, KeepTogether,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT

# ── Palette ────────────────────────────────────────────────────────────────
C_DARK     = colors.HexColor("#0f0f1a")
C_ACCENT   = colors.HexColor("#7c6af7")
C_ACCENT2  = colors.HexColor("#4fd1c7")
C_ACCENT3  = colors.HexColor("#f7c76a")
C_SUCCESS  = colors.HexColor("#6af7a4")
C_DANGER   = colors.HexColor("#f76a7c")
C_MUTED    = colors.HexColor("#6b6b80")
C_TEXT     = colors.HexColor("#1a1a2e")
C_BG_LIGHT = colors.HexColor("#f4f4fb")
C_WHITE    = colors.white
C_BORDER   = colors.HexColor("#e0e0ef")

W, H = A4


def _styles():
    base = getSampleStyleSheet()
    def s(name, **kw):
        return ParagraphStyle(name, **kw)

    return {
        "title"   : s("CVTitle",   fontName="Helvetica-Bold",   fontSize=22, textColor=C_DARK,   spaceAfter=4),
        "subtitle": s("CVSub",     fontName="Helvetica",         fontSize=11, textColor=C_MUTED,  spaceAfter=12),
        "h1"      : s("CVH1",      fontName="Helvetica-Bold",   fontSize=14, textColor=C_ACCENT,  spaceBefore=14, spaceAfter=6),
        "h2"      : s("CVH2",      fontName="Helvetica-Bold",   fontSize=11, textColor=C_TEXT,    spaceBefore=8,  spaceAfter=4),
        "body"    : s("CVBody",    fontName="Helvetica",         fontSize=9,  textColor=C_TEXT,    spaceAfter=3,   leading=14),
        "muted"   : s("CVMuted",   fontName="Helvetica",         fontSize=8,  textColor=C_MUTED,   spaceAfter=2),
        "mono"    : s("CVMono",    fontName="Courier",           fontSize=8,  textColor=C_ACCENT,  spaceAfter=2),
        "center"  : s("CVCenter",  fontName="Helvetica",         fontSize=9,  textColor=C_TEXT,    alignment=TA_CENTER),
        "score"   : s("CVScore",   fontName="Helvetica-Bold",   fontSize=36, textColor=C_ACCENT,  alignment=TA_CENTER, spaceAfter=2),
        "grade"   : s("CVGrade",   fontName="Helvetica-Bold",   fontSize=18, textColor=C_TEXT,    alignment=TA_CENTER, spaceAfter=4),
        "rec"     : s("CVRec",     fontName="Helvetica-Oblique", fontSize=10, textColor=C_MUTED,  alignment=TA_CENTER, spaceAfter=12),
        "chip"    : s("CVChip",    fontName="Courier",           fontSize=7,  textColor=C_ACCENT),
        "footer"  : s("CVFooter",  fontName="Helvetica",         fontSize=7,  textColor=C_MUTED,  alignment=TA_CENTER),
    }


def _bar(score: float, width_pts: float = 300) -> Table:
    """Render a horizontal progress bar as a 2-cell table."""
    fill_w = max(width_pts * (score / 100), 2)
    rest_w = width_pts - fill_w

    bar_color = C_SUCCESS if score >= 70 else C_ACCENT3 if score >= 45 else C_DANGER

    data  = [["", ""]]
    style = TableStyle([
        ("BACKGROUND",  (0, 0), (0, 0), bar_color),
        ("BACKGROUND",  (1, 0), (1, 0), C_BG_LIGHT),
        ("LINEABOVE",   (0, 0), (-1, -1), 0, colors.white),
        ("LINEBELOW",   (0, 0), (-1, -1), 0, colors.white),
        ("LINEBEFORE",  (0, 0), (0, 0),   0, colors.white),
        ("LINEAFTER",   (-1, -1), (-1, -1), 0, colors.white),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white]),
        ("VALIGN",      (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING",  (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ])
    return Table(data, colWidths=[fill_w, rest_w], rowHeights=[8], style=style)


def _score_color(score: float):
    if score >= 70: return C_SUCCESS
    if score >= 45: return C_ACCENT3
    return C_DANGER


# ── Single Candidate Report ────────────────────────────────────────────────
def generate_candidate_report(
    resume    : Dict[str, Any],
    score_data: Dict[str, Any],
    output_path: str,
) -> str:
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=20*mm, rightMargin=20*mm,
        topMargin=18*mm,  bottomMargin=18*mm,
    )
    st    = _styles()
    story = []
    bd    = score_data.get("breakdown", {})

    # ── Header block ────────────────────────────────────────────────────────
    name  = resume.get("name", "Unknown Candidate")
    email = resume.get("email", "")
    phone = resume.get("phone", "")
    loc   = resume.get("location", "")
    li    = resume.get("linkedin", "")
    gh    = resume.get("github", "")

    contact_parts = [p for p in [email, phone, loc] if p]
    links_parts   = [p for p in [li, gh] if p]

    header_data = [[
        Paragraph(name, st["title"]),
        Paragraph(
            f"Score: <b>{score_data['total_score']}</b>/100 · Grade: <b>{score_data['grade']}</b>",
            ParagraphStyle("hdr_score", fontName="Helvetica-Bold", fontSize=13,
                           textColor=C_ACCENT, alignment=TA_RIGHT)
        ),
    ]]
    header_tbl = Table(header_data, colWidths=[doc.width * 0.65, doc.width * 0.35])
    header_tbl.setStyle(TableStyle([
        ("VALIGN",       (0,0),(-1,-1), "BOTTOM"),
        ("TOPPADDING",   (0,0),(-1,-1), 0),
        ("BOTTOMPADDING",(0,0),(-1,-1), 6),
    ]))
    story.append(header_tbl)

    if contact_parts:
        story.append(Paragraph("  ·  ".join(contact_parts), st["muted"]))
    if links_parts:
        story.append(Paragraph("  ·  ".join(links_parts), st["muted"]))
    story.append(HRFlowable(width="100%", thickness=1, color=C_BORDER, spaceAfter=10))

    # ── Score overview ───────────────────────────────────────────────────────
    story.append(Paragraph("Screening Score", st["h1"]))
    story.append(Paragraph(score_data.get("recommendation", ""), st["rec"]))

    # Breakdown table
    rows = [["Category", "Score", "Bar", "Weight"]]
    weights = {"Completeness":"20%","Skills Match":"35%","Experience":"20%","Education":"15%","Presentation":"10%"}
    for sub in bd.values():
        lbl  = sub["label"]
        sc   = sub["score"]
        rows.append([
            Paragraph(lbl, st["body"]),
            Paragraph(f"<b>{sc:.0f}</b>/100", ParagraphStyle("sc", fontName="Helvetica-Bold",
                       fontSize=9, textColor=_score_color(sc))),
            _bar(sc, 140),
            Paragraph(weights.get(lbl, ""), st["muted"]),
        ])

    tbl = Table(rows, colWidths=[90, 55, 150, 35])
    tbl.setStyle(TableStyle([
        ("BACKGROUND",  (0,0),(-1,0), C_ACCENT),
        ("TEXTCOLOR",   (0,0),(-1,0), C_WHITE),
        ("FONTNAME",    (0,0),(-1,0), "Helvetica-Bold"),
        ("FONTSIZE",    (0,0),(-1,0), 9),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[C_WHITE, C_BG_LIGHT]),
        ("GRID",        (0,0),(-1,-1), 0.3, C_BORDER),
        ("VALIGN",      (0,0),(-1,-1), "MIDDLE"),
        ("TOPPADDING",  (0,0),(-1,-1), 5),
        ("BOTTOMPADDING",(0,0),(-1,-1), 5),
        ("LEFTPADDING", (0,0),(-1,-1), 8),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 10))

    # Strengths / Weaknesses
    sw_data = [[
        [Paragraph("Strengths", ParagraphStyle("sw_h", fontName="Helvetica-Bold", fontSize=9, textColor=C_SUCCESS))] +
        [Paragraph(f"• {s}", st["body"]) for s in (score_data.get("strengths") or ["None identified"])],

        [Paragraph("Weaknesses", ParagraphStyle("sw_h2", fontName="Helvetica-Bold", fontSize=9, textColor=C_DANGER))] +
        [Paragraph(f"• {w}", st["body"]) for w in (score_data.get("weaknesses") or ["None identified"])],
    ]]

    sw_tbl = Table([[sw_data[0][0], sw_data[0][1]]], colWidths=[doc.width/2 - 5]*2)
    sw_tbl.setStyle(TableStyle([
        ("VALIGN",      (0,0),(-1,-1), "TOP"),
        ("BACKGROUND",  (0,0),(0,0), colors.HexColor("#f0fff6")),
        ("BACKGROUND",  (1,0),(1,0), colors.HexColor("#fff0f3")),
        ("BOX",         (0,0),(0,0), 0.5, C_SUCCESS),
        ("BOX",         (1,0),(1,0), 0.5, C_DANGER),
        ("LEFTPADDING", (0,0),(-1,-1), 8),
        ("TOPPADDING",  (0,0),(-1,-1), 8),
        ("BOTTOMPADDING",(0,0),(-1,-1), 8),
    ]))
    story.append(sw_tbl)
    story.append(Spacer(1, 12))

    # ── Skills ───────────────────────────────────────────────────────────────
    tech = resume.get("skills", {}).get("technical", [])
    soft = resume.get("skills", {}).get("soft", [])
    if tech or soft:
        story.append(HRFlowable(width="100%", thickness=0.5, color=C_BORDER, spaceAfter=6))
        story.append(Paragraph("Skills Profile", st["h1"]))
        if tech:
            story.append(Paragraph("<b>Technical:</b>  " + "  ·  ".join(tech), st["body"]))
        if soft:
            story.append(Paragraph("<b>Soft Skills:</b>  " + "  ·  ".join(soft), st["body"]))
        story.append(Spacer(1, 8))

    # ── Experience ───────────────────────────────────────────────────────────
    exp = resume.get("experience", [])
    if exp:
        story.append(HRFlowable(width="100%", thickness=0.5, color=C_BORDER, spaceAfter=6))
        story.append(Paragraph("Work Experience", st["h1"]))
        for e in exp[:5]:
            title   = e.get("title", "—")
            company = e.get("company", "")
            dur     = e.get("duration", "")
            desc    = e.get("description", "")
            header  = f"<b>{title}</b>" + (f"  —  {company}" if company else "") + (f"  <font color='#6b6b80'>{dur}</font>" if dur else "")
            story.append(KeepTogether([
                Paragraph(header, st["h2"]),
                Paragraph(desc[:200] if desc else "", st["body"]) if desc else Spacer(1,2),
                Spacer(1, 4),
            ]))

    # ── Education ────────────────────────────────────────────────────────────
    edu = resume.get("education", [])
    if edu:
        story.append(HRFlowable(width="100%", thickness=0.5, color=C_BORDER, spaceAfter=6))
        story.append(Paragraph("Education", st["h1"]))
        for e in edu:
            deg  = e.get("degree", "—")
            inst = e.get("institution", "")
            yr   = e.get("year", "")
            gpa  = e.get("gpa", "")
            sub  = "  ·  ".join(p for p in [inst, yr, f"GPA {gpa}" if gpa else ""] if p)
            story.append(Paragraph(f"<b>{deg}</b>", st["h2"]))
            if sub: story.append(Paragraph(sub, st["muted"]))
            story.append(Spacer(1, 4))

    # ── Certifications ───────────────────────────────────────────────────────
    certs = resume.get("certifications", [])
    if certs:
        story.append(HRFlowable(width="100%", thickness=0.5, color=C_BORDER, spaceAfter=6))
        story.append(Paragraph("Certifications", st["h1"]))
        for c in certs:
            story.append(Paragraph(f"• {c}", st["body"]))

    # ── Footer ───────────────────────────────────────────────────────────────
    story.append(Spacer(1, 16))
    story.append(HRFlowable(width="100%", thickness=0.5, color=C_BORDER, spaceAfter=4))
    story.append(Paragraph(
        f"Generated by CV Analyzer  ·  {datetime.now().strftime('%B %d, %Y at %H:%M')}",
        st["footer"]
    ))

    doc.build(story)
    return output_path


# ── Batch Ranking Report ───────────────────────────────────────────────────
def generate_batch_report(
    ranked    : List[Dict[str, Any]],
    job_desc  : str,
    output_path: str,
) -> str:
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=20*mm, rightMargin=20*mm,
        topMargin=18*mm,  bottomMargin=18*mm,
    )
    st    = _styles()
    story = []
    now   = datetime.now().strftime("%B %d, %Y")

    # ── Cover header ────────────────────────────────────────────────────────
    story.append(Paragraph("Candidate Ranking Report", st["title"]))
    story.append(Paragraph(f"Generated: {now}  ·  {len(ranked)} candidates screened", st["subtitle"]))
    story.append(HRFlowable(width="100%", thickness=2, color=C_ACCENT, spaceAfter=14))

    # ── Summary stats ────────────────────────────────────────────────────────
    avg    = sum(r["score"] for r in ranked) / max(len(ranked), 1)
    top    = ranked[0] if ranked else {}
    qual   = sum(1 for r in ranked if r["score"] >= 65)

    stats_data = [[
        [Paragraph("Total", st["muted"]), Paragraph(str(len(ranked)), st["score"])],
        [Paragraph("Qualified (≥65)", st["muted"]), Paragraph(str(qual), st["score"])],
        [Paragraph("Avg Score", st["muted"]), Paragraph(f"{avg:.1f}", st["score"])],
        [Paragraph("Top Score", st["muted"]), Paragraph(f"{top.get('score',0):.1f}", st["score"])],
    ]]
    stats_tbl = Table(
        [[c[0] for c in stats_data[0]], [c[1] for c in stats_data[0]]],
        colWidths=[doc.width/4]*4,
    )
    stats_tbl.setStyle(TableStyle([
        ("BACKGROUND",  (0,0),(-1,-1), C_BG_LIGHT),
        ("BOX",         (0,0),(-1,-1), 0.5, C_BORDER),
        ("INNERGRID",   (0,0),(-1,-1), 0.3, C_BORDER),
        ("ALIGN",       (0,0),(-1,-1), "CENTER"),
        ("VALIGN",      (0,0),(-1,-1), "MIDDLE"),
        ("TOPPADDING",  (0,0),(-1,-1), 8),
        ("BOTTOMPADDING",(0,0),(-1,-1), 4),
    ]))
    story.append(stats_tbl)
    story.append(Spacer(1, 16))

    # ── Job description excerpt ───────────────────────────────────────────────
    if job_desc:
        story.append(Paragraph("Job Description (excerpt)", st["h1"]))
        excerpt = job_desc.strip()[:400].replace("\n", " ")
        story.append(Paragraph(excerpt + ("…" if len(job_desc) > 400 else ""), st["body"]))
        story.append(Spacer(1, 10))

    # ── Ranked table ──────────────────────────────────────────────────────────
    story.append(Paragraph("Ranked Candidates", st["h1"]))

    col_w = [20, 90, 100, 60, 50, 55, doc.width - 20 - 90 - 100 - 60 - 50 - 55]
    header_row = ["#", "Name", "Email", "Score", "Grade", "Exp.", "Top Skills"]
    rows = [header_row]

    for r in ranked:
        skills_str = ", ".join((r.get("breakdown", {}).get("skills_match", {}).get("matched") or [])[:3])
        rows.append([
            str(r["rank"]),
            r.get("name", "—")[:20],
            (r.get("email", "—") or "—")[:22],
            f"{r['score']:.1f}/100",
            r.get("breakdown", {}).get("education", {}).get("level", ""),
            f"{r.get('breakdown',{}).get('experience',{}).get('years_detected',0)}y",
            skills_str[:35],
        ])

    tbl = Table(rows, colWidths=col_w, repeatRows=1)

    row_colors = []
    for i, r in enumerate(ranked, start=1):
        sc = r["score"]
        bg = colors.HexColor("#e8fff1") if sc >= 70 else colors.HexColor("#fffbe8") if sc >= 50 else colors.HexColor("#fff0f0")
        row_colors.append(("BACKGROUND", (0, i), (-1, i), bg))

    tbl.setStyle(TableStyle([
        ("BACKGROUND",   (0,0),(-1,0), C_ACCENT),
        ("TEXTCOLOR",    (0,0),(-1,0), C_WHITE),
        ("FONTNAME",     (0,0),(-1,0), "Helvetica-Bold"),
        ("FONTSIZE",     (0,0),(-1,0), 8),
        ("FONTSIZE",     (0,1),(-1,-1), 8),
        ("GRID",         (0,0),(-1,-1), 0.3, C_BORDER),
        ("VALIGN",       (0,0),(-1,-1), "MIDDLE"),
        ("TOPPADDING",   (0,0),(-1,-1), 5),
        ("BOTTOMPADDING",(0,0),(-1,-1), 5),
        ("LEFTPADDING",  (0,0),(-1,-1), 5),
        *row_colors,
    ]))
    story.append(tbl)

    # ── Individual snapshots for top 3 ────────────────────────────────────────
    story.append(Spacer(1, 16))
    story.append(HRFlowable(width="100%", thickness=1, color=C_BORDER, spaceAfter=8))
    story.append(Paragraph("Top 3 Candidate Snapshots", st["h1"]))

    for r in ranked[:3]:
        bd = r.get("breakdown", {})
        medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(r["rank"], "")
        story.append(KeepTogether([
            Paragraph(f"#{r['rank']} {r.get('name','—')}  —  {r['score']:.1f}/100", st["h2"]),
            Paragraph(r.get("email", ""), st["muted"]),
            _bar(r["score"], doc.width),
            Spacer(1, 4),
            Paragraph(
                "  ·  ".join(r.get("strengths", [])) or "No notable strengths",
                ParagraphStyle("snap", fontName="Helvetica", fontSize=8, textColor=C_SUCCESS)
            ),
            Spacer(1, 10),
        ]))

    # ── Footer ────────────────────────────────────────────────────────────────
    story.append(HRFlowable(width="100%", thickness=0.5, color=C_BORDER, spaceAfter=4))
    story.append(Paragraph(
        f"CV Analyzer  ·  Confidential Screening Report  ·  {now}",
        st["footer"]
    ))

    doc.build(story)
    return output_path
