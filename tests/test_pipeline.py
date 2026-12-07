"""Tests for the plugin's scripts and HQ files, run against the fictional persona Alex Example.

Run: python3 -m unittest discover -s tests -v
Needs: reportlab, pdfplumber, pypdf (pip install -r requirements.txt); node (optional, for the HQ page script check)
"""
import datetime as dt
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "job-search-pipeline"
S = PLUGIN / "scripts"
EX = PLUGIN / "examples" / "alex-example"
TODAY = dt.date.today().isoformat()


def run(*args, stdin=None, cwd=None, check=False):
    r = subprocess.run([sys.executable, *map(str, args)], input=stdin, capture_output=True, text=True, cwd=cwd)
    if check and r.returncode != 0:
        raise AssertionError(r.stdout + r.stderr)
    return r


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def build(self, content=EX / "content.json"):
        pdf = self.tmp / "AExample-CV-ContosoRetail-DataAnalyst.pdf"
        run(S / "build_cv.py", content, pdf, check=True)
        return pdf

    def gate(self, content, pdf):
        return run(S / "check_cv.py", content, EX / "posting.md", EX / "profile.md", pdf, "--rules", EX / "cv_rules.json")


class CvGate(Base):
    def test_example_cv_passes(self):
        r = self.gate(EX / "content.json", self.build())
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("PASS", r.stdout)

    def test_invented_claims_fail(self):
        c = json.loads((EX / "content.json").read_text())
        c["headline"] = "Senior Data Analyst | SQL · Power BI"
        c["experience"][0]["bullets"][0] += " Expert in SQL; lifted sales 37%."
        c["keywords"].append("Snowflake")
        bad = self.tmp / "bad.json"
        bad.write_text(json.dumps(c))
        r = self.gate(bad, self.build(bad))
        self.assertEqual(r.returncode, 1)
        for needle in ("seniority", "Power BI", "Snowflake", "Proficiency level", "Number not in profile: 37"):
            self.assertIn(needle, r.stdout)

    def test_pdf_required(self):
        r = run(S / "check_cv.py", EX / "content.json", EX / "posting.md", EX / "profile.md")
        self.assertEqual(r.returncode, 1)


class Dedupe(Base):
    def known(self, records):
        src = self.tmp / "records.jsonl"
        src.write_text("\n".join(json.dumps(r) for r in records))
        run(S / "dedupe.py", "known", src, "--out", self.tmp / "known.json", check=True)
        return self.tmp / "known.json"

    def test_check_verdicts_and_memory(self):
        k = self.known([{"id": "hc-1", "source_id": "1", "company": "Contoso Retail", "title": "Data Analyst",
                         "location": "Dublin, Ireland"}])
        lines = "\n".join(json.dumps(x) for x in [
            {"id": "a1", "company": "Contoso Retail", "title": "Senior Data Analyst", "location": "Dublin, Ireland", "posted": TODAY},
            {"id": "a2", "company": "Fabrikam", "title": "BI Analyst", "location": "Cork", "posted": TODAY},
            {"id": "a2", "company": "Fabrikam", "title": "BI Analyst", "location": "Cork", "posted": TODAY},
            {"id": "a3", "company": "Fabrikam", "title": "Analyst", "location": "Cork", "posted": "2001-01-01"},
            {"id": "a4", "company": "Fabrikam"},
        ]) + "\nnot json\n"
        out = run(S / "dedupe.py", "check", "--known", k, stdin=lines, check=True).stdout.splitlines()
        self.assertEqual([x.split()[0] for x in out], ["DUPKEY", "NEW", "KNOWN", "OLD", "BADLINE", "BADLINE", "TIME"])
        # NEW candidates are remembered for later searches in the same run
        again = json.dumps({"id": "a9", "company": "Fabrikam", "title": "BI Analyst", "location": "Cork, Ireland", "posted": TODAY})
        self.assertTrue(run(S / "dedupe.py", "check", "--known", k, stdin=again, check=True).stdout.startswith("DUPKEY a9"))

    def test_places_in_any_order_are_duplicates(self):
        k = self.known([{"id": "j1", "company": "Litware", "title": "Analyst", "location": "Dublin; Cork (hybrid)"}])
        line = json.dumps({"id": "x", "company": "Litware", "title": "Analyst", "location": "Cork / Dublin", "posted": TODAY})
        self.assertTrue(run(S / "dedupe.py", "check", "--known", k, stdin=line, check=True).stdout.startswith("DUPKEY"))

    def test_precheck_and_logged_application_blocks_rediscovery(self):
        k = self.known([{"id": "logged-fabrikam-data-analyst-20261203", "company": "Fabrikam", "title": "Data Analyst",
                         "location": "Cork, Ireland"}])
        inbox = "\n".join(json.dumps(x) for x in [
            {"id": "hc-9", "company": "Fabrikam", "title": "Data Analyst", "location": "Cork, Ireland", "posted": TODAY, "source": "hc"},
            {"id": "hc-old", "company": "Northwind", "title": "Analyst", "location": "Cork", "posted": "2001-01-01", "source": "hc"},
            {"id": "manual-old", "company": "Litware", "title": "Analyst", "location": "Cork", "posted": "2001-01-01", "source": "manual"},
            {"id": "hc-new", "company": "Northwind", "title": "BI Analyst", "location": "Cork", "posted": TODAY, "source": "hc"},
            {"id": "hc-new2", "company": "Northwind", "title": "BI Analyst", "location": "Cork", "posted": TODAY, "source": "hc"},
        ])
        out = run(S / "dedupe.py", "precheck", "--known", k, stdin=inbox, check=True).stdout
        self.assertIn("DROP hc-9 | duplicate", out)
        self.assertIn("DROP hc-old | posted", out)
        self.assertIn("KEEP manual-old", out)
        self.assertIn("KEEP hc-new\n", out)
        self.assertIn("DROP hc-new2 | duplicate", out)


class HqTools(Base):
    def test_vocab(self):
        v = PLUGIN / "hq" / "seed" / "config" / "vocab.json"
        self.assertEqual(run(S / "hq_tools.py", "vocab", v, "job_status", "ready", "method", "other").returncode, 0)
        r = run(S / "hq_tools.py", "vocab", v, "job_status", "interviewing")
        self.assertEqual(r.returncode, 1)
        self.assertIn("REFUSED", r.stdout)

    def test_fingerprint(self):
        pdf = self.build()
        fp = json.loads(run(S / "hq_tools.py", "fingerprint", pdf, check=True).stdout)
        self.assertEqual(fp["sha256"], hashlib.sha256(pdf.read_bytes()).hexdigest())
        self.assertEqual((fp["bytes"], fp["pages"]), (pdf.stat().st_size, 1))

    def test_bundle_carries_every_system_file_with_fingerprints(self):
        out = self.tmp / "bundle"
        run(S / "hq_tools.py", "bundle", "--out", out, check=True)
        meta = json.loads((out / "system" / "meta.json").read_text())
        self.assertEqual(meta["plugin_version"], json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text())["version"])
        for f in ("prompt_find.md", "prompt_score.md", "prompt_watchdog.md", "build_cv.py", "check_cv.py",
                  "cvfonts.py", "dedupe.py", "hq_tools.py"):
            self.assertIn(f, meta["files"])
            served = out / "system" / meta["served"][f]
            self.assertEqual(meta["sha256"][f], hashlib.sha256(served.read_bytes()).hexdigest())
            self.assertFalse(served.name.endswith(".py"), "the viewer does not serve .py files")
        for f in ("index.html", "seed/vocab.json", "seed/cv_playbook.md"):
            self.assertTrue((out / f).is_file())
        for f in meta["files"]:
            if f.endswith(".md"):
                self.assertNotIn("{{", (out / "system" / meta["served"][f]).read_text(), f)

    def test_config_ops(self):
        out = self.tmp / "c.json"
        run(S / "hq_tools.py", "config", "--profile", EX / "profile.md", "--cv-rules", EX / "cv_rules.json", "--out", out, check=True)
        ops = json.loads(out.read_text())
        self.assertEqual([o["path"] for o in ops], ["config/settings", "config/profile", "config/cv_rules"])
        self.assertIn("Alex Example", ops[1]["data"]["markdown"])

    def test_scheduled_prompts_filled(self):
        out = run(S / "hq_tools.py", "tasks", "--hq-url", "https://x", "--slug", "s1", check=True).stdout
        self.assertEqual(out.count("=== Job Search"), 3)
        self.assertNotIn("{{", out)
        self.assertEqual(out.count("https://x"), 3)

    def test_bundled_scripts_run_from_a_fresh_folder(self):
        """A scheduled run saves the system/ scripts from HQ into an empty folder and runs them there."""
        out = self.tmp / "bundle"
        run(S / "hq_tools.py", "bundle", "--out", out, check=True)
        work = self.tmp / "run"
        work.mkdir()
        for f in json.loads((out / "system" / "meta.json").read_text())["files"]:
            if f.endswith(".py"):
                shutil.copy(out / "system" / json.loads((out / "system" / "meta.json").read_text())["served"][f], work / f)
        shutil.copy(EX / "content.json", work)
        run(work / "build_cv.py", work / "content.json", work / "cv.pdf", cwd=work, check=True)
        r = run(work / "check_cv.py", work / "content.json", EX / "posting.md", EX / "profile.md", work / "cv.pdf",
                "--rules", EX / "cv_rules.json", cwd=work)
        self.assertEqual(r.returncode, 0, r.stdout)


class Settings(unittest.TestCase):
    def test_settings_template_has_every_preference(self):
        d = json.loads((PLUGIN / "hq" / "seed" / "config" / "settings.json").read_text())
        self.assertIn("home_location", d)
        self.assertIn("work_modes", d["_locations_help"])
        for k in ("seniority_levels", "employment_types", "extra_industries"):
            self.assertIn(k, d["search"])
        self.assertIn("relocation_threshold", d["scoring"])

    def test_stage_instructions_use_the_preferences(self):
        find = (PLUGIN / "hq" / "system" / "prompt_find.md").read_text()
        score = (PLUGIN / "hq" / "system" / "prompt_score.md").read_text()
        for k in ("work_modes", "seniority_levels", "employment_types"):
            self.assertIn(k, find)
            self.assertIn(k, score)
        self.assertIn("relocation_threshold", score)


class HqPage(unittest.TestCase):
    def test_page_script_parses(self):
        html = (PLUGIN / "hq" / "index.html").read_text()
        self.assertTrue(html.startswith("<!DOCTYPE html>"))
        js = re.search(r"<script>\n(.*)</script>", html, re.S).group(1)
        if not shutil.which("node"):
            self.skipTest("node not installed")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
            f.write(js)
        r = subprocess.run(["node", "--check", f.name], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_install_check_ignores_key_order(self):
        """The database returns the fingerprint list in a different order; the page must compare by file name."""
        html = (PLUGIN / "hq" / "index.html").read_text()
        self.assertIn("sameFiles(installed.sha256,bundled.sha256)", html)
        self.assertNotIn("JSON.stringify(installed.sha256", html)

    def test_page_has_no_personal_data_and_no_markup_injection(self):
        html = (PLUGIN / "hq" / "index.html").read_text()
        self.assertNotIn("innerHTML", html)
        for word in ("Sevilay", "Girgin", "Istanbul", "Türkiye"):
            self.assertNotIn(word, html)


if __name__ == "__main__":
    unittest.main()
