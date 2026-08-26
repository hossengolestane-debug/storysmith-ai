"""Manuscript export: DOCX (primary), Markdown, TXT."""

from __future__ import annotations

import re
from html import unescape
from io import BytesIO
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from storysmith.db.engine import ProjectDB
from storysmith.services.persian import is_rtl_language, normalize_letters


def _plain(html: str | None) -> str:
    if not html:
        return ""
    text = re.sub(r"<br\s*/?>", "\n", html, flags=re.I)
    text = re.sub(r"</p>", "\n\n", text, flags=re.I)
    text = re.sub(r"</h[1-6]>", "\n\n", text, flags=re.I)
    text = re.sub(r"<hr[^>]*>", "\n* * *\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    return unescape(text).strip()


def _set_run_rtl(run, rtl: bool) -> None:
    rpr = run._element.get_or_add_rPr()
    for tag in ("w:rtl", "w:cs"):
        node = rpr.find(qn(tag))
        if rtl:
            if node is None:
                rpr.append(run._element.makeelement(qn(tag), {}))
        elif node is not None:
            rpr.remove(node)


def build_docx(profile: dict, chapters: list[dict], scenes_by_chapter: dict[str, list[dict]]) -> bytes:
    language = (profile or {}).get("language") or "en"
    rtl = is_rtl_language(language)
    title = profile.get("title") or "Untitled"
    working = profile.get("working_title") or ""

    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1.25)
    section.right_margin = Inches(1.25)
    footer = section.footer
    footer.is_linked_to_previous = False
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    # PAGE field
    fld = run._element.makeelement(qn("w:fldChar"), {qn("w:fldCharType"): "begin"})
    run._element.append(fld)
    instr = run._element.makeelement(qn("w:instrText"), {qn("xml:space"): "preserve"})
    instr.text = " PAGE "
    run._element.append(instr)
    run._element.append(run._element.makeelement(qn("w:fldChar"), {qn("w:fldCharType"): "end"}))

    # Title page
    tp = doc.add_paragraph()
    tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = tp.add_run(title)
    r.bold = True
    r.font.size = Pt(28)
    r.font.color.rgb = RGBColor(0x1A, 0x16, 0x12)
    _set_run_rtl(r, rtl)
    if working and working != title:
        sub = doc.add_paragraph()
        sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
        sr = sub.add_run(working)
        sr.italic = True
        sr.font.size = Pt(14)
        _set_run_rtl(sr, rtl)
    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    mr = meta.add_run(profile.get("genre") or "")
    mr.font.size = Pt(12)
    doc.add_page_break()

    font_name = "Tahoma" if rtl else "Times New Roman"
    for ch in chapters:
        heading = doc.add_paragraph()
        heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
        hr = heading.add_run(ch.get("title") or f"Chapter {ch.get('number')}")
        hr.bold = True
        hr.font.size = Pt(18)
        hr.font.name = font_name
        _set_run_rtl(hr, rtl)
        heading.paragraph_format.space_after = Pt(18)

        for scene in scenes_by_chapter.get(ch["id"], []):
            body = _plain(scene.get("content"))
            if rtl:
                body = normalize_letters(body)
            if not body:
                continue
            if scene.get("title") and len(scenes_by_chapter.get(ch["id"], [])) > 1:
                sep = doc.add_paragraph()
                sep.alignment = WD_ALIGN_PARAGRAPH.CENTER
                sep.add_run("* * *")
            for para in re.split(r"\n\s*\n", body):
                para = para.strip()
                if not para:
                    continue
                p = doc.add_paragraph()
                p.paragraph_format.first_line_indent = Inches(0.3)
                p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.DOUBLE
                if rtl:
                    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                    pPr = p._element.get_or_add_pPr()
                    pBidi = p._element.makeelement(qn("w:bidi"), {})
                    pPr.append(pBidi)
                run = p.add_run(para)
                run.font.name = font_name
                run.font.size = Pt(12)
                _set_run_rtl(run, rtl)
        doc.add_page_break()

    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


async def export_docx(db: ProjectDB) -> bytes:
    profile = await db.fetchone("SELECT * FROM project_profile LIMIT 1")
    chapters = await db.fetchall("SELECT * FROM chapters ORDER BY sort_order, number")
    scenes = await db.fetchall("SELECT * FROM scenes ORDER BY sort_order, number")
    by_ch: dict[str, list] = {}
    for s in scenes:
        by_ch.setdefault(s["chapter_id"], []).append(s)
    return build_docx(profile or {}, chapters, by_ch)


async def export_markdown(db: ProjectDB) -> str:
    profile = await db.fetchone("SELECT * FROM project_profile LIMIT 1") or {}
    chapters = await db.fetchall("SELECT * FROM chapters ORDER BY sort_order, number")
    scenes = await db.fetchall("SELECT * FROM scenes ORDER BY sort_order, number")
    lines = [f"# {profile.get('title') or 'Untitled'}", ""]
    by_ch: dict[str, list] = {}
    for s in scenes:
        by_ch.setdefault(s["chapter_id"], []).append(s)
    for ch in chapters:
        lines.append(f"## {ch.get('title')}")
        lines.append("")
        for scene in by_ch.get(ch["id"], []):
            body = _plain(scene.get("content"))
            if body:
                lines.append(body)
                lines.append("")
                lines.append("* * *")
                lines.append("")
    return "\n".join(lines).rstrip() + "\n"


async def export_txt(db: ProjectDB) -> str:
    md = await export_markdown(db)
    return re.sub(r"^#+\s*", "", md, flags=re.M)


def write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
