"""Font discovery shared by build_cv.py and check_cv.py.

CVs must embed a real TrueType font: with reportlab's built-in Helvetica, some
PDF text readers used by applicant tracking systems read the bullet character as
"(cid:127)". The first family found below is used. Override with the environment
variable CV_FONT_DIR plus CV_FONT_REGULAR / CV_FONT_BOLD / CV_FONT_ITALIC file names.
"""
import os
from pathlib import Path

FAMILIES = [
    # (folder, regular, bold, italic)
    ("/usr/share/fonts/truetype/crosextra", "Carlito-Regular.ttf", "Carlito-Bold.ttf", "Carlito-Italic.ttf"),
    ("/usr/share/fonts/truetype/liberation", "LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf", "LiberationSans-Italic.ttf"),
    ("/usr/share/fonts/truetype/dejavu", "DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans-Oblique.ttf"),
    ("/System/Library/Fonts/Supplemental", "Arial.ttf", "Arial Bold.ttf", "Arial Italic.ttf"),
    ("/Library/Fonts", "Arial.ttf", "Arial Bold.ttf", "Arial Italic.ttf"),
    ("C:/Windows/Fonts", "calibri.ttf", "calibrib.ttf", "calibrii.ttf"),
    ("C:/Windows/Fonts", "arial.ttf", "arialbd.ttf", "ariali.ttf"),
]


def find_family():
    if os.environ.get("CV_FONT_DIR"):
        d = Path(os.environ["CV_FONT_DIR"])
        fam = (d / os.environ.get("CV_FONT_REGULAR", "Regular.ttf"),
               d / os.environ.get("CV_FONT_BOLD", "Bold.ttf"),
               d / os.environ.get("CV_FONT_ITALIC", "Italic.ttf"))
        if all(p.is_file() for p in fam):
            return fam
    for folder, *names in FAMILIES:
        fam = tuple(Path(folder) / n for n in names)
        if all(p.is_file() for p in fam):
            return fam
    raise SystemExit("No TrueType font family found for the CV. Install Carlito, Liberation Sans or DejaVu Sans, "
                     "or set CV_FONT_DIR, CV_FONT_REGULAR, CV_FONT_BOLD and CV_FONT_ITALIC.")


def register():
    """Register the family as 'Body' in reportlab and return the regular font path."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    regular, bold, italic = find_family()
    if "Body" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("Body", str(regular)))
        pdfmetrics.registerFont(TTFont("Body-Bold", str(bold)))
        pdfmetrics.registerFont(TTFont("Body-Italic", str(italic)))
        pdfmetrics.registerFontFamily("Body", normal="Body", bold="Body-Bold", italic="Body-Italic",
                                      boldItalic="Body-Bold")
    return regular
