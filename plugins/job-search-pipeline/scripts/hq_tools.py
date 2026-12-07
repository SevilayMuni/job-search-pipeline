#!/usr/bin/env python3
"""Helpers for the HQ (the user's Job Search HQ page and its database).

Usage:
  python3 hq_tools.py vocab <vocab.json> <list> <value> [<list> <value> ...]
      OK, or REFUSED with exit 1 when a value is not on its list (job_status, application_status, cv_status, method).
      Run it before every write of a status or method.
  python3 hq_tools.py fingerprint <pdf>
      {"sha256", "bytes", "pages"} of the exact file that passed check_cv.
  python3 hq_tools.py bundle --out DIR
      Assembles the files to publish as the user's HQ artifact: index.html, system/ (stage instructions, scripts,
      meta.json) and seed/ (default vocab and CV playbook). The HQ page's "Install pipeline files" button copies
      system/ and the missing defaults into the database itself, with fingerprints, so no code passes through a chat.
  python3 hq_tools.py config [--profile profile.md] [--settings settings.json] [--cv-rules cv_rules.json] [--out config_ops.json]
      The db_write ops for the user's own config documents (settings, profile, cv_rules). New HQ only: no ifVersion.
  python3 hq_tools.py tasks --hq-url URL --slug SLUG
      Prints the scheduled-task prompts (Find, Score & CVs, watchdog) filled in for this HQ.
"""
import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ["build_cv.py", "check_cv.py", "cvfonts.py", "dedupe.py", "hq_tools.py"]


def fill(text, url, slug):
    return text.replace("{{HQ_URL}}", url).replace("{{HQ_SLUG}}", slug)


def version():
    return json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())["version"]


def bundle(out):
    out = Path(out)
    (out / "system").mkdir(parents=True, exist_ok=True)
    (out / "seed").mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "hq" / "index.html", out / "index.html")
    prompts = sorted(p.name for p in (ROOT / "hq" / "system").glob("prompt_*.md"))
    for name in prompts:
        shutil.copy2(ROOT / "hq" / "system" / name, out / "system" / name)
    for f in SCRIPTS:  # served as .txt: the artifact viewer does not serve .py files to the page
        shutil.copy2(ROOT / "scripts" / f, out / "system" / f"{f}.txt")
    files = prompts + SCRIPTS
    served = {f: f"{f}.txt" if f.endswith(".py") else f for f in files}
    meta = {"plugin_version": version(), "files": files, "served": served,
            "sha256": {f: hashlib.sha256((out / "system" / served[f]).read_bytes()).hexdigest() for f in files}}
    (out / "system" / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    for f in ("vocab.json", "cv_playbook.md"):
        shutil.copy2(ROOT / "hq" / "seed" / "config" / f, out / "seed" / f)
    return meta


def config_ops(a):
    seed = ROOT / "hq" / "seed" / "config"
    settings = json.loads(Path(a.settings or seed / "settings.json").read_text(encoding="utf-8"))
    profile = Path(a.profile or seed / "profile.md").read_text(encoding="utf-8")
    rules = json.loads(Path(a.cv_rules or seed / "cv_rules.json").read_text(encoding="utf-8"))
    return [{"op": "set", "path": "config/settings", "data": settings},
            {"op": "set", "path": "config/profile", "data": {"markdown": profile}},
            {"op": "set", "path": "config/cv_rules", "data": rules}]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("vocab")
    v.add_argument("vocab_file")
    v.add_argument("pairs", nargs="+")
    f = sub.add_parser("fingerprint")
    f.add_argument("pdf")
    bd = sub.add_parser("bundle")
    bd.add_argument("--out", required=True)
    cf = sub.add_parser("config")
    cf.add_argument("--profile")
    cf.add_argument("--settings")
    cf.add_argument("--cv-rules")
    cf.add_argument("--out", default="config_ops.json")
    tk = sub.add_parser("tasks")
    tk.add_argument("--hq-url", required=True)
    tk.add_argument("--slug", required=True)
    a = ap.parse_args()

    if a.cmd == "vocab":
        voc = json.load(open(a.vocab_file, encoding="utf-8"))
        if len(a.pairs) % 2:
            sys.exit("give <list> <value> pairs")
        bad = [f"{val!r} is not on the {lst} list (allowed: {', '.join(voc.get(lst, []))})"
               for lst, val in zip(a.pairs[::2], a.pairs[1::2]) if val not in voc.get(lst, [])]
        print("REFUSED: " + "; ".join(bad) if bad else "OK")
        sys.exit(1 if bad else 0)
    if a.cmd == "fingerprint":
        data = Path(a.pdf).read_bytes()
        try:
            from pypdf import PdfReader
            pages = len(PdfReader(a.pdf).pages)
        except Exception:  # noqa: BLE001
            pages = None
        print(json.dumps({"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data), "pages": pages}))
        return
    if a.cmd == "bundle":
        meta = bundle(a.out)
        print(f"HQ bundle v{meta['plugin_version']}: index.html, {len(meta['files'])} system files, 2 defaults -> {a.out}")
        return
    if a.cmd == "tasks":
        for name, title in (("find", "Job Search — 1 Find"), ("score", "Job Search — 2 Score & CVs"),
                            ("watchdog", "Job Search — watchdog")):
            print(f"=== {title} ===")
            print(fill((ROOT / "hq" / "scheduled" / f"{name}.md").read_text(encoding="utf-8"), a.hq_url, a.slug))
        return
    ops = config_ops(a)
    Path(a.out).write_text(json.dumps(ops, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(ops)} config documents -> {a.out}. Send them in one db_write call.")


if __name__ == "__main__":
    main()
