---
name: apply
description: Applies to the ready jobs in the user's Job Search HQ with them in the chat - fills forms in their own browser only from the master profile, uploads the fingerprint-checked CV from HQ, stops before Submit for their explicit approval, then logs the application in HQ and learns their writing voice from their edits. Run only when the user asks to apply.
disable-model-invocation: true
argument-hint: "[number of jobs, or a company]"
---

# Apply (the user approves every submission)

Read `${CLAUDE_PLUGIN_ROOT}/references/governance.md` first: rules 1–4 and 7 are the heart of this skill. This skill
needs the user present; if a schedule started it, reply that applying needs the user and stop.
Find the user's HQ (list_artifacts, query "Job Search HQ", their own) and note its slug. `S` means
`python3 "${CLAUDE_PLUGIN_ROOT}/scripts`.

## 1. Queue
- Read config/profile (`markdown`; its "Standard Application Answers" and "Voice" sections), config/vocab
  (→ vocab.json) and voice_samples (may be empty).
- db_query jobs where status == "ready". Order by method (quick_form, check_at_apply, account_portal, email, other),
  highest score first within each.
- Each ready job's cv_pool_id must resolve to a cv_pool record with status "ready" or "used"; otherwise list the job
  as "CV missing" and skip it. A job with cv_stale true is rebuilt with tailor-cv before applying.
- Show the queue as "score · title · company · city · apply route" and ask how many to do now (default up to 5).

## 2. Browser
Use the user's browser through the connected ~~browser tool (`${CLAUDE_PLUGIN_ROOT}/CONNECTORS.md`), loading any skill
this session lists for it first. Work only in new tabs; never touch the user's own tabs. No browser tool → give the
user each job's link and CV file, and log the applications when they confirm.

## 3. Per job
1. **The CV file.** db_get cv_pool/<id>. read_asset its asset_id (slug = HQ) and save the file under the record's
   filename. `S/hq_tools.py" fingerprint <file>`: its sha256 (and bytes) must equal the record's. Different, a
   malformed fingerprint, or a missing record → do not apply with any CV; tell the user (rebuild or skip). Upload only
   this verified file; never a rebuilt copy.
2. **LinkedIn Easy Apply jobs** (ats "LinkedIn Easy Apply"): never open LinkedIn. Give the user the link, the verified
   CV and drafts for any free-text questions they mention (step 8). They apply on LinkedIn themselves; when they
   confirm, log it (step 5). Next job.
3. **Open** apply_url (or url) in a new tab. A listing page → follow its Apply button to the employer's own form.
   Record the real application URL and ATS; correct `method` if it was wrong (checked with `S/hq_tools.py" vocab`).
4. **Sign-in or sign-up page** → stop; the user signs in or creates the account themselves. **CAPTCHA** → the user solves it.
5. **Fill** from the profile only: name, contact, location, links, education, work history. Upload the verified CV.
6. **Standard answers** (salary for the matching market, notice period, relocation, work authorization,
   demographics): only when the form asks, only as written in the profile; mark each "standard answer" in the review.
   Never convert currencies or invent a figure.
7. **Opt-ins**: leave unticked, or untick, every optional box beyond this application. A box required to submit →
   flag it for the user; never tick it yourself.
8. **Free-text questions** (why this company, cover letter): draft from the posting (postings/<job id>) and the
   profile, with one concrete example tied to something specific in the posting; the form's limit, else 80–150 words;
   in the user's voice (profile "Voice" section, voice_samples); no invented facts, no clichés.
9. **Leave for the user**: questions the standard answers do not cover, AI-use declarations, ID or passport numbers,
   legal declarations, consent and privacy boxes.
10. **Stop before Submit.**

## 4. Review and submit
After a batch (up to ~5 forms), one review list per job: fields filled, standard answers used, boxes left unticked,
drafts in full, open questions. The user approves, edits or skips. Put their final text in, show it, and submit only
the jobs they explicitly approve in chat. Confirm the confirmation page appeared; decline any post-submit alert,
talent-community or account offer.

## 5. Log each confirmed application (ONE db_write per job)
Check the labels first: `S/hq_tools.py" vocab vocab.json job_status applied application_status in_progress method <method>`.
- set applications/app-<job id> = {job_id, company, position, date, method, method_note, status: "in_progress",
  status_updated, location, posting_url, apply_url (confirmed), cv_pool_ids (every CV actually uploaded), logged_by:
  "apply", created};
- update cv_pool/<id> (ifVersion) for each uploaded CV: append "app-<job id>" to used_by, used_on (if empty),
  status "used", updated. A used record is locked: never change its file, sha256, filename or storage;
- update jobs/<job id> (ifVersion): status "applied", applied_on, confirmed apply_url, ats, method.
Refused because a record changed → read it again and resend once; refused again → tell the user what was not logged.
Skipped jobs → status "skipped". Email jobs → draft the email with the CV for the user to send; log after they
confirm. The user can also log or undo applications in HQ's Applied tab.

## 6. Learn the user's voice
For each free-text answer the user rewrote (not ones approved unchanged), set voice_samples/<date>-<job id>-<n> =
{date, job_id, company, question, draft, final, note}. With at least 4 such samples from 2 or more sessions, and after
every 4 new ones, rewrite the profile's "## Voice" section (update config/profile with ifVersion): 5–10 bullets on
style only (length, sentence length, formality, openings, phrases kept and removed). Never facts. Show it to the user.

## 7. Wrap up
One line per job: applied / waiting on the user / skipped. Close the tabs you opened.
