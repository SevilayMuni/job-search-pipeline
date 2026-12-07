#!/usr/bin/env python3
"""ATS-friendly CV builder: content.json in, one-column PDF out.

Usage:
  python3 build_cv.py content.json            -> writes <file_prefix>-CV-<Company>-<Position>.pdf next to content.json
  python3 build_cv.py content.json out.pdf    -> writes out.pdf

Layout choices (each one is checked again by check_cv.py's parse test):
- single column; no tables, text boxes, images or header/footer text
- standard section headings in a fixed order; an embedded TrueType font; real selectable text
- links: the visible text is the URL itself, so a parser that drops link targets still keeps it
Inline links in any text field: [visible text](https://url)

content.json fields: name, headline, contact [..], links [..], summary, skills [[label, text], ..],
experience [{title, org, dates, sub, bullets}], projects [{name, link, tools, bullets}],
education [{degree, school, dates, sub}], certifications [..], languages, keywords [..],
company, position, file_position, file_prefix, target.
"""
import json
import re
import sys
import unicodedata
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cvfonts  # noqa: E402

from reportlab.lib.colors import HexColor  # noqa: E402
from reportlab.lib.enums import TA_CENTER  # noqa: E402
from reportlab.lib.pagesizes import A4, LETTER  # noqa: E402
from reportlab.lib.styles import ParagraphStyle  # noqa: E402
from reportlab.lib.units import mm  # noqa: E402
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate  # noqa: E402
from reportlab.platypus.flowables import HRFlowable  # noqa: E402

MARGIN_MM = 16  # check_cv.py measures the headline against this line width
INK, ACC, MUT = HexColor("#1b1f23"), HexColor("#1f4e5f"), HexColor("#4a5560")
LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")


def styles():
    def ps(name, **k):
        base = dict(fontName="Body", fontSize=10.2, leading=13.1, textColor=INK)
        base.update(k)
        return ParagraphStyle(name, **base)
    return {
        "name": ps("name", fontName="Body-Bold", fontSize=20, leading=24, alignment=TA_CENTER),
        "head": ps("head", fontSize=11, leading=14, alignment=TA_CENTER, textColor=ACC),
        "contact": ps("contact", fontSize=9.8, leading=12.6, alignment=TA_CENTER, textColor=MUT),
        "h": ps("h", fontName="Body-Bold", fontSize=11.5, leading=14, textColor=ACC, spaceBefore=7, spaceAfter=1),
        "p": ps("p"),
        "sub": ps("sub", fontName="Body-Italic", fontSize=9.8, leading=12.4, textColor=MUT),
        "b": ps("b", leftIndent=11, bulletIndent=2, spaceBefore=1.2, bulletFontName="Body", bulletFontSize=10.2),
        "role": ps("role", fontSize=10.6, leading=13.6, spaceBefore=2),
    }


def t(s):
    """Escape text, then turn [text](url) into clickable links."""
    out, last = [], 0
    for m in LINK.finditer(s):
        out.append(escape(s[last:m.start()]))
        out.append(f'<a href="{escape(m.group(2))}" color="#1f4e8f">{escape(m.group(1))}</a>')
        last = m.end()
    out.append(escape(s[last:]))
    return "".join(out)


def pascal(s, maxlen=48):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    out = ""
    for w in re.findall(r"[A-Za-z0-9]+", s):
        w = w if w.isupper() and len(w) <= 4 else w[:1].upper() + w[1:]
        if len(out) + len(w) > maxlen:
            break
        out += w
    return out or "Role"


def default_name(c):
    prefix = c.get("file_prefix") or pascal(c["name"], 30)
    return f"{prefix}-CV-{pascal(c.get('company', 'Company'), 30)}-{pascal(c.get('file_position') or c.get('position', 'Role'))}.pdf"


def build(c, out):
    cvfonts.register()
    S = styles()
    page = LETTER if c.get("page_size", "").upper() == "LETTER" else A4
    doc = SimpleDocTemplate(out, pagesize=page, leftMargin=MARGIN_MM * mm, rightMargin=MARGIN_MM * mm,
                            topMargin=13 * mm, bottomMargin=13 * mm,
                            title=f"{c['name']} - CV - {c.get('company', '')} {c.get('position', '')}".strip(),
                            author=c["name"], subject=c.get("target", ""), keywords=", ".join(c.get("keywords", [])))
    st = [Paragraph(t(c["name"]), S["name"]), Paragraph(t(c["headline"]), S["head"]),
          Paragraph(" | ".join(t(x) for x in c["contact"]), S["contact"])]
    if c.get("links"):
        st.append(Paragraph(" | ".join(t(x) for x in c["links"]), S["contact"]))

    def section(title):
        st.append(Paragraph(escape(title.upper()), S["h"]))
        st.append(HRFlowable(width="100%", thickness=0.6, color=ACC, spaceBefore=0, spaceAfter=3))

    def role_line(bold, rest):
        tail = f' <font color="#4a5560">| {t(rest)}</font>' if rest else ""
        return Paragraph(f"<b>{t(bold)}</b>" + tail, S["role"])

    def bullet(text):
        return Paragraph(t(text), S["b"], bulletText="•")

    section("Professional Summary")
    st.append(Paragraph(t(c["summary"]), S["p"]))
    section("Skills")
    for k, v in c["skills"]:
        st.append(Paragraph(f"<b>{t(k)}:</b> {t(v)}", S["b"]))
    section("Professional Experience")
    for j in c["experience"]:
        blk = [role_line(f"{j['title']}, {j['org']}", j["dates"])]
        if j.get("sub"):
            blk.append(Paragraph(t(j["sub"]), S["sub"]))
        bl = [bullet(b) for b in j["bullets"]]
        st.append(KeepTogether(blk + bl[:2]))
        st.extend(bl[2:])
    if c.get("projects"):
        section("Selected Projects")
        for p in c["projects"]:
            tools = p["tools"] + (f" | {p['link']}" if p.get("link") else "")
            st.append(KeepTogether([role_line(p["name"], ""), Paragraph(t(tools), S["sub"])]
                                   + [bullet(b) for b in p["bullets"]]))
    section("Education")
    for ed in c["education"]:
        st.append(role_line(f"{ed['degree']}, {ed['school']}", ed["dates"]))
        if ed.get("sub"):
            st.append(Paragraph(t(ed["sub"]), S["sub"]))
    if c.get("certifications"):
        section("Certifications")
        for x in c["certifications"]:
            st.append(bullet(x))
    if c.get("languages"):
        section("Languages")
        st.append(Paragraph(t(c["languages"]), S["p"]))
    doc.build(st)
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    src = Path(sys.argv[1])
    content = json.load(open(src, encoding="utf-8"))
    target = sys.argv[2] if len(sys.argv) > 2 else str(src.parent / default_name(content))
    print(build(content, target))
