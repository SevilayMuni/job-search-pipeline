#!/usr/bin/env python3
"""Deterministic quality gate for a tailored CV. Every rule comes from config/cv_rules.json.

Usage:
  python3 check_cv.py content.json posting.md profile.md cv.pdf [--rules cv_rules.json]   (default ./cv_rules.json)
      full gate: content rules + ATS parse test (the PDF is required)
  python3 check_cv.py --ats content.json cv.pdf
      ATS parse test only

Prints WARN / FAIL lines, then PASS or FAIL. Exit code 0 only on PASS.
Needs pdfplumber and pypdf; pdftotext (poppler) is used as a third reader when installed.

Why a script and not a prompt: a language model reviewing its own CV drifts (it passed
an invented tool and a fact moved to the wrong employer in real runs). Facts, numbers,
tools, structure and parseability are checked by code; judgement is left to the HR review.
"""
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

HEADINGS = ["PROFESSIONAL SUMMARY", "SKILLS", "PROFESSIONAL EXPERIENCE", "SELECTED PROJECTS",
            "EDUCATION", "CERTIFICATIONS", "LANGUAGES"]
BAD_CHARS = re.compile("[\\ufb00-\\ufb06\\ue000-\\uf8ff\\ufffd]|\\(cid:\\d+\\)")
LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")
SMALL = {"&", "and", "or", "of", "for", "to", "in", "on", "with", "the", "a", "an", "vs", "via"}
TITLE_TERM = re.compile(r"\b\w*[A-Z]\w*[A-Z]\w*\b")  # words with 2+ capitals: PRIIPs, SAP, TapSuite
DEFAULT_LEVELS = ["advanced", "expert", "expertise in", "proficient", "proficiency", "fluent", "fluency",
                  "intermediate", "beginner", "basic knowledge", "strong command", "mastery"]


def plain(s):
    return LINK.sub(lambda m: m.group(1), s)


def _nfkc(s):
    return unicodedata.normalize("NFKC", s)


def _squash(s):
    return re.sub(r"\s+", "", _nfkc(s))


def _tokens(s):
    return set(re.findall(r"[a-z0-9]+", _nfkc(s).lower()))


def _word(term):
    return r"(?<![\w-])" + re.escape(term) + r"(?![\w-])"


def title_case_ok(label):
    for w in re.split(r"[\s/]+", label):
        w = w.strip("()-:,")
        if not w or w.lower() in SMALL or not w[0].isalpha():
            continue
        if not w[0].isupper():
            return False
    return True


def headline_width_ratio(text):
    """Rendered headline width as a share of the usable line width (1.0 = one full line)."""
    import cvfonts
    from build_cv import MARGIN_MM
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    cvfonts.register()
    usable = A4[0] - 2 * MARGIN_MM * mm
    return pdfmetrics.stringWidth(plain(text), "Body", 11) / usable


# ---------------------------------------------------------------- ATS parse test
def expected_in_order(c):
    items = [("headline", c["headline"]), ("summary", c["summary"])]
    items += [("skills line", f"{k}: {v}") for k, v in c["skills"]]
    for j in c["experience"]:
        items.append(("experience header", f"{j['title']}, {j['org']}"))
        if j.get("sub"):
            items.append(("experience sub-line", j["sub"]))
        items += [("experience bullet", b) for b in j["bullets"]]
    for p in c.get("projects", []):
        items.append(("project name", p["name"]))
        items += [("project bullet", b) for b in p["bullets"]]
    items += [("education line", f"{ed['degree']}, {ed['school']}") for ed in c["education"]]
    items += [("certification", x) for x in c.get("certifications", [])]
    if c.get("languages"):
        items.append(("languages", c["languages"]))
    return [(label, plain(s)) for label, s in items]


def ats_parse_test(c, pdf, fails, warns):
    """Read the PDF the way an applicant tracking system would, with several independent readers."""
    texts, reader = {}, None
    try:
        import pdfplumber
        with pdfplumber.open(pdf) as d:
            texts["pdfplumber"] = "\n".join((p.extract_text() or "") for p in d.pages)
    except Exception as e:  # noqa: BLE001
        warns.append(f"pdfplumber could not read the PDF: {e}")
    try:
        from pypdf import PdfReader
        reader = PdfReader(pdf)
        texts["pypdf"] = "\n".join((p.extract_text() or "") for p in reader.pages)
    except Exception as e:  # noqa: BLE001
        warns.append(f"pypdf could not read the PDF: {e}")
    if shutil.which("pdftotext"):
        try:
            r = subprocess.run(["pdftotext", "-enc", "UTF-8", pdf, "-"], capture_output=True, text=True, timeout=60)
            if r.returncode == 0:
                texts["pdftotext"] = r.stdout
        except Exception as e:  # noqa: BLE001
            warns.append(f"pdftotext failed: {e}")
    if len(texts) < 2:
        fails.append("ATS parse test needs two PDF text readers (pip install pdfplumber pypdf); got: "
                     + (", ".join(texts) or "none"))
        return

    expected = expected_in_order(c)
    heads = [h for h in HEADINGS
             if (h != "SELECTED PROJECTS" or c.get("projects")) and (h != "LANGUAGES" or c.get("languages"))
             and (h != "CERTIFICATIONS" or c.get("certifications"))]
    contact = [plain(x) for x in c.get("contact", []) + c.get("links", [])]

    for tool, raw in texts.items():
        if len(raw.strip()) < 300:
            fails.append(f"[{tool}] the PDF has almost no text layer ({len(raw.strip())} characters)")
            continue
        if BAD_CHARS.search(raw):
            fails.append(f"[{tool}] ligature, private-use or unmapped characters in the text layer")
        if not _nfkc(raw).strip().startswith(c["name"]):
            fails.append(f"[{tool}] the first text read is not the name '{c['name']}'")
        sq = _squash(raw)
        for item in contact:
            if _squash(item) not in sq:
                fails.append(f"[{tool}] contact or link text not read intact: {item[:50]}")
        found = [ln.strip() for ln in raw.splitlines() if ln.strip() in HEADINGS]
        if found != heads:
            fails.append(f"[{tool}] section headings read as {found}, expected {heads}")
        pos = 0
        for label, s in expected:
            key = _squash(s)
            i = sq.find(key, pos)
            if i >= 0:
                pos = i + len(key)
            elif key in sq:
                fails.append(f"[{tool}] out of reading order ({label}): {s[:50]}")
            else:
                fails.append(f"[{tool}] not read intact ({label}): {s[:50]}")

    names = list(texts)
    for a in range(len(names)):
        for b in range(a + 1, len(names)):
            ta, tb = _tokens(texts[names[a]]), _tokens(texts[names[b]])
            sim = len(ta & tb) / max(1, len(ta | tb))
            if sim < 0.97:
                fails.append(f"PDF readers disagree: {names[a]} and {names[b]} share only {sim:.0%} of their words")

    if reader is not None:
        uris = set()
        for p in reader.pages:
            for a in (p.get("/Annots") or []):
                try:
                    act = a.get_object().get("/A")
                    uri = act.get_object().get("/URI") if act else None
                    if uri:
                        uris.add(str(uri).rstrip("/"))
                except Exception:  # noqa: BLE001
                    pass
        want = {u.rstrip("/") for _, u in LINK.findall(json.dumps(c, ensure_ascii=False))}
        for u in sorted(want - uris):
            fails.append(f"Link missing in the PDF (not clickable): {u}")
        md = reader.metadata or {}
        if (md.get("/Author") or "") != c["name"]:
            fails.append(f"PDF author metadata is {md.get('/Author')!r}, expected {c['name']!r}")
        if c["name"] not in (md.get("/Title") or ""):
            fails.append(f"PDF title metadata does not contain '{c['name']}'")


# ---------------------------------------------------------------- content rules
def kwnorm(s):
    s = _nfkc(s).lower().replace("&", " and ")
    s = re.sub(r"is(e|ed|es|ing|ation|ations)\b", r"iz\1", s)  # UK -> US spelling
    s = re.sub(r"ell(ing|ed)\b", r"el\1", s)                     # modelling -> modeling
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9+#]+", " ", s)).strip()


def has_word(w, words):
    if len(w) <= 3:
        return w in words
    stem = w[:-1] if w.endswith("s") else w
    pre = stem[:max(4, len(stem) - 1)]
    return any(x.startswith(pre) for x in words)


def content_rules(c, posting, profile, R, fails, warns):
    exp, pr = c["experience"], c.get("projects", [])
    name = R.get("candidate_name")
    if name and c.get("name") != name:
        fails.append(f"CV name must be exactly {name!r}; got {c.get('name')!r}")

    # fixed job titles for given employers
    for ft in R.get("fixed_titles", []):
        for e in exp:
            if ft["org_contains"].lower() in e["org"].lower() and e["title"] != ft["title"]:
                fails.append(f"Job title at {e['org']} must be {ft['title']!r}; got {e['title']!r}")

    # a pinned last bullet (e.g. a publication link) in a given entry
    for pin in R.get("pinned_last_bullet", []):
        e = next((e for e in exp if pin["org_contains"].lower() in e["org"].lower()), None)
        if e and (not e["bullets"] or pin["must_contain"] not in e["bullets"][-1]):
            fails.append(f"Last bullet of {e['org']} must contain {pin['must_contain']!r}")

    # entries that must appear on every CV (e.g. a career break or study period that closes a timeline gap)
    for req in R.get("required_entries", []):
        e = next((x for x in exp if x["title"] == req["title"]), None)
        if not e:
            fails.append(f"Missing required experience entry {req['title']!r}")
            continue
        for fld in ("org", "dates"):
            if req.get(fld) and e[fld] != req[fld]:
                fails.append(f"{req['title']!r} {fld} must be {req[fld]!r}; got {e[fld]!r}")
        lo, hi = req.get("min_bullets", 1), req.get("max_bullets", 99)
        if not lo <= len(e["bullets"]) <= hi:
            fails.append(f"{req['title']!r} needs {lo}-{hi} bullets; has {len(e['bullets'])}")
        gi = exp.index(e)
        for key, cmp in (("after_org_contains", lambda i: i > gi), ("before_org_contains", lambda i: i < gi)):
            if req.get(key):
                o = next((i for i, x in enumerate(exp) if req[key].lower() in x["org"].lower()), None)
                if o is not None and cmp(o):
                    side = "after" if key.startswith("after") else "before"
                    fails.append(f"{req['title']!r} must come {side} the {req[key]} entry")

    # projects
    P = R.get("projects", {})
    lo, hi = P.get("min", 0), P.get("max", 99)
    if not lo <= len(pr) <= hi:
        fails.append(f"{len(pr)} projects; the rules allow {lo} to {hi}")
    if P.get("extra_needs_reason") and len(pr) > lo and not c.get("extra_projects_reason"):
        fails.append(f"More than {lo} projects without `extra_projects_reason` naming the posting's distinct topic areas")
    for p in pr:
        if len(p["bullets"]) < P.get("min_bullets", 1):
            fails.append(f"Project {p['name']!r} has fewer than {P.get('min_bullets')} bullets")
        if P.get("require_number") and not re.search(r"\d", " ".join(p["bullets"])):
            fails.append(f"Project {p['name']!r} shows no number")
        if p.get("link") and not LINK.search(p["link"]):
            fails.append(f"Project {p['name']!r} link not in [visible url](url) form")

    # labels
    for label, _ in c["skills"]:
        if not title_case_ok(label):
            fails.append(f"Skill label not in Title Case: {label!r}")
    for p in pr:
        if not title_case_ok(p["name"].split(":")[0]):
            fails.append(f"Project name not in Title Case: {p['name']!r}")

    # headline and summary
    sen = R.get("headline_seniority_words", [])
    if sen and re.search(r"\b(" + "|".join(map(re.escape, sen)) + r")\b", c["headline"]):
        fails.append("Headline claims a seniority level")
    if R.get("headline_one_line", True):
        try:
            hr = headline_width_ratio(c["headline"])
            if hr > 1.0:
                fails.append(f"Headline is {hr:.0%} of the line width and wraps; drop the weakest must-have or shorten it")
        except SystemExit as e:
            fails.append(f"Could not measure the headline width: {e}")
    if len(c["summary"].split()) > R.get("summary_max_words", 75):
        fails.append(f"Summary is {len(c['summary'].split())} words; max {R.get('summary_max_words', 75)}")
    if R.get("headline_title_terms_from_profile", True):
        generic = set(R.get("generic_title_terms", []))
        for term in sorted(set(TITLE_TERM.findall(plain(c["headline"]).split("|")[0]))):
            if term not in generic and not re.search(_word(term), profile):
                fails.append(f"Headline job title names {term!r}, which is not in the profile; use the posting's generic role name")

    # the visible body text, used by the text-wide rules
    blobs = [c["headline"], c["summary"]] + [f"{k} {v}" for k, v in c["skills"]]
    blobs += [b for e in exp for b in e["bullets"]] + [e.get("sub", "") for e in exp]
    blobs += [b for p in pr for b in p["bullets"]] + [p["name"] + " " + p["tools"] for p in pr]
    body = plain(" \n".join(blobs))
    low = body.lower()
    every = plain(json.dumps(c, ensure_ascii=False))

    for b in R.get("banned_phrases", []):
        if b.lower() in low:
            fails.append(f"Cliché or vague phrase: {b!r}")
    for tool in R.get("tools_not_held", []):
        if re.search(_word(tool), body) and not re.search(_word(tool), profile):
            fails.append(f"Lists a tool or framework not in the profile: {tool}")
    for b in [b for e in exp for b in e["bullets"]] + [b for p in pr for b in p["bullets"]]:
        n = len(plain(b).split())
        if n > R.get("bullet_warn_words", 34):
            warns.append(f"Long bullet ({n} words): {plain(b)[:60]}…")

    # terms that may only appear for some postings or roles
    role = f"{c.get('position', '')} {c.get('target', '')}"
    for rule in R.get("conditional_terms", []):
        scope = {"certifications": " ".join(c.get("certifications", [])), "body": body}.get(rule.get("scope"), every)
        if not re.search(rule["pattern"], scope, re.I):
            continue
        ok = False
        if rule.get("allowed_when_posting_matches") and re.search(rule["allowed_when_posting_matches"], posting, re.I):
            ok = True
        if rule.get("allowed_when_role_matches") and re.search(rule["allowed_when_role_matches"], role, re.I):
            ok = True
        if rule.get("override_field") and c.get(rule["override_field"]):
            ok = True
        if not ok:
            fails.append(f"{rule['label']} appear(s) on a CV where the rules do not allow them"
                         + (f" (or fill {rule['override_field']})" if rule.get("override_field") else ""))
    for rule in R.get("must_accompany", []):
        if re.search(rule["when"], body, re.I) and not re.search(rule["require"], body, re.I):
            fails.append(rule.get("message") or f"{rule['when']!r} appears without {rule['require']!r}")

    # keywords go into PDF metadata: they may only repeat the visible text
    if R.get("keywords_backed_by_text", True):
        nb = " " + kwnorm(body) + " "
        words = set(nb.split())
        for k in c.get("keywords", []):
            nk = kwnorm(k)
            if nk and f" {nk} " not in nb and not all(has_word(w, words) for w in nk.split()):
                fails.append(f"Keyword not backed by the visible CV text: {k!r}")

    # no proficiency levels outside the Languages line and certificate names
    lv = R.get("level_words", DEFAULT_LEVELS)
    if lv:
        pat = re.compile(r"\b(" + "|".join(map(re.escape, lv)) + r")\b", re.I)
        allow = [a.lower() for a in R.get("level_words_allowed_in", [])]
        for m in sorted({m.group(0) for m in pat.finditer(body)}, key=str.lower):
            if not any(m.lower() in a for a in allow):
                fails.append(f"Proficiency level claimed ({m!r}); state levels on application forms, not in the CV")

    # every number in the CV must exist in the profile
    if R.get("numbers_from_profile", True):
        prof_nums = {n.replace(",", "").rstrip(".") for n in re.findall(r"\d[\d,]*(?:\.\d+)?", profile)}
        for num in sorted(set(re.findall(r"\d[\d,]*(?:\.\d+)?", body))):
            if num.replace(",", "").rstrip(".") not in prof_nums:
                fails.append(f"Number not in profile: {num}")

    # posting keywords the candidate has (from the profile's skills inventory) must appear
    inv_head = R.get("skills_inventory_heading", "Skills Inventory")
    if inv_head:
        m = re.search(r"^##\s+" + re.escape(inv_head) + r".*?$(.*?)(?=^## |\Z)", profile, re.I | re.M | re.S)
        if not m:
            fails.append(f"Profile has no '## {inv_head}' section")
        else:
            terms = {x.strip() for ln in m.group(1).splitlines() if ":" in ln for x in ln.split(":", 1)[1].split(",")}
            pl = posting.lower()
            missing = sorted(x for x in terms if len(x) > 2 and re.search(_word(x.lower()), pl) and x.lower() not in low)
            if missing:
                fails.append("Posting keywords the candidate has (Skills Inventory) but the CV lacks: " + ", ".join(missing))


def load_rules(path):
    p = Path(path) if path else Path("cv_rules.json")
    if not p.is_file():
        sys.exit("cv_rules.json not found: pass --rules (in HQ runs it is config/cv_rules saved to a file)")
    return json.load(open(p, encoding="utf-8"))


def report(fails, warns):
    for w in warns:
        print("WARN", w)
    for f in fails:
        print("FAIL", f)
    print("PASS" if not fails else f"FAIL ({len(fails)} issues)")
    return 0 if not fails else 1


def main(argv):
    rules_path = None
    if "--rules" in argv:
        i = argv.index("--rules")
        rules_path = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    if argv and argv[0] == "--ats":
        c = json.load(open(argv[1], encoding="utf-8"))
        fails, warns = [], []
        ats_parse_test(c, argv[2], fails, warns)
        return report(fails, warns)
    if len(argv) < 4:
        print(__doc__)
        print("FAIL the PDF is required as the 4th argument (the parse test needs it)")
        return 1
    cj, pj, prof, pdf = argv[:4]
    R = load_rules(rules_path)
    c = json.load(open(cj, encoding="utf-8"))
    posting = open(pj, encoding="utf-8").read()
    profile = open(prof, encoding="utf-8").read()
    fails, warns = [], []
    content_rules(c, posting, profile, R, fails, warns)
    import pdfplumber
    with pdfplumber.open(pdf) as d:
        if len(d.pages) > R.get("max_pages", 2):
            fails.append(f"PDF has {len(d.pages)} pages; max {R.get('max_pages', 2)}")
    ats_parse_test(c, pdf, fails, warns)
    return report(fails, warns)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
