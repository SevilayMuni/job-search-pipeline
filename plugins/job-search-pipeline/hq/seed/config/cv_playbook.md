# CV Playbook (v1)

How every tailored CV is drafted, reviewed and stored. Edit it to change how your CVs are written;
raise `playbook_version` in settings.json when you do, so every CV records which version built it.
Editing the playbook never makes existing CVs stale by itself: flag a job with `cv_stale: true` when a change matters for it.

Every CV is drafted fresh for one posting from ONE source: config/profile.md. Nothing is copied from earlier CVs,
no bullet is pre-written, and no section has fixed content.

## 1. Read the posting first
Before writing anything, list: the exact job title; the must-have requirements; the nice-to-haves;
the 3–5 things the job does day to day; the distinct topic areas it covers.

Then build the requirement-to-evidence table, `evidence.json`, one row per must-have, nice-to-have and duty:
`{req, kind: "must" | "nice" | "duty", evidence: "stated" | "inferred" | "gap", source, basis, cv_where}`
- **stated**: the profile says it directly. `source` = the section, job or project.
- **inferred**: it follows from a specific job, project or result. `source` names it; `basis` says why in one line.
  An inference may rephrase, generalise or name the skill a piece of work shows. It may NOT move a fact to another
  employer, project or period, add a number, or state a proficiency level or seniority.
- **gap**: it cannot be shown. It never appears on the CV.
Draft only from stated and inferred rows; record in `cv_where` where each claim appears.

## 2. Select by relevance
Go through the whole profile and pick only what serves this posting:
- Experience: for each role, the achievements that prove the posting's day-to-day work (typically 3–6 bullets for the
  most relevant role, fewer for others), most relevant first.
- Projects: the most relevant ones, within the limits in cv_rules.json. Each shows build, method and result with a number.
- Certifications: only relevant ones, most relevant first.
- Skills: 4–5 lines grouped the way this posting groups its needs. Line 1 holds the posting's must-haves that the
  candidate has, in the posting's own words. Never list a tool the profile does not contain.
- Optional details (conferences, teaching, awards) only when the posting asks for that angle.

## 3. Draft
- Bullets: action + what + how/tool + result, about 32 words at most. Keep every number exactly as in the profile.
- Headline: the posting's title without seniority words + 3–4 must-haves the candidate has. If the title names a
  product, regulation or system the profile lacks, use the generic role name instead. It must fit on one line.
- Summary: 3–4 sentences, at most 75 words: who the candidate is in the posting's terms, the strongest proof,
  the most relevant project, education.
- Standard section headings, in this order: Professional Summary, Skills, Professional Experience, Selected Projects,
  Education, Certifications, Languages. Skill labels, project names and job titles in Title Case.
- No proficiency levels outside the Languages line. Keywords (PDF metadata) only from the visible CV text.
- No clichés (see banned_phrases in cv_rules.json). Length 1–2 pages; never pad.

## 4. Quality gate
Terms: **regenerate** = `python3 build_cv.py content.json`; **check** = `python3 check_cv.py content.json posting.md profile.md <pdf> --rules cv_rules.json`;
**coverage** = how many of the posting's must-haves and nice-to-haves that the candidate has appear in the CV text.
The PDF that is saved is always the one that passed the most recent check.

1. **First pass.** Regenerate and check; fix every FAIL until PASS. Keep this version and its coverage.
2. **A. Independent HR review.** Hand the draft to one helper agent acting as the hiring manager, which did not write it. It answers six
   pass/fail questions (top third shows the top 3 must-haves; every bullet matches a requirement; no generic line;
   most relevant item first; no provable must-have left out; every claim traceable to an evidence row) and gives an
   advisory shortlist verdict. Apply its fixes in ONE round; reject any fix that would add something the profile and
   evidence table do not support, and log why. Regenerate and check until PASS.
3. **B. No regression.** If coverage dropped below the first pass, go back to the first-pass version.
4. **C. Final claim check.** Compare tools, numbers, job titles, organisation names, seniority, certificates and
   measured results with the profile; remove anything the profile does not contain. Change nothing else.
5. **Final check** (only if C removed something): regenerate and check, at most 2 fix attempts, never re-adding a
   removed item. Still failing → the job stays `cv_pending` with the reason in `cv_issue`.
6. **Save** with POOL SAVE (system/prompt_score, step 3.6): fingerprint, upload to HQ, record, read back. Never by hand.

Log for each CV: check results per stage, the six review answers, fixes applied or rejected (and why), coverage
{first_pass, after_review, final}, whether B reverted, and each item C removed.
