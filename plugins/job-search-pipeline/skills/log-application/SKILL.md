---
name: log-application
description: Records in the user's Job Search HQ an application they made themselves - LinkedIn Easy Apply, a company site or email - so the job is marked applied, the CV they sent is locked, and the pipeline never proposes that job again. Use when the user says "I applied to X on LinkedIn", "log this application", "I used Easy Apply for", "mark X as applied". The HQ page's "Mark applied" button and "Log an application" form do the same.
argument-hint: "[company, job title, where you applied]"
---

# Log an application made outside the pipeline

Read `${CLAUDE_PLUGIN_ROOT}/references/governance.md`. Record only what the user says; never open LinkedIn or any
site to check, and never fill or submit anything. Find the user's HQ (list_artifacts, query "Job Search HQ").

1. **Facts** (ask only for what is missing): company, job title, location, where they applied (LinkedIn Easy Apply,
   company site, email, other), the link if they have it, the date if not today.
2. **Find the job** in HQ: db_query jobs where company == <company>, and match the title and place (dedupe.py keys).
   - Found: use it. If it is "ready", its cv_pool_id is the CV they most likely sent: confirm with the user.
   - Not found: you will create jobs/logged-<company-title slug>-<YYYYMMDD> = {title, company, location, url,
     status: "applied", applied_on, method: "other", method_note, source: "logged", found: <date>, notes: "Applied
     outside the pipeline; logged from chat."} so a later search treats it as a duplicate.
   - An application doc for this job already exists → tell the user and stop.
3. **Check labels**: write config/vocab to vocab.json and run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/hq_tools.py" vocab
   vocab.json job_status applied application_status in_progress method <method>` (method "email" for email,
   "quick_form"/"account_portal" for the employer's own form, else "other"; the detail goes in method_note).
4. **Save** in ONE db_write: applications/app-<job id> = {job_id, company, position, date, method, method_note,
   status: "in_progress", status_updated, location, posting_url, apply_url, cv_pool_ids: [<pool id>] or [],
   logged_by: "chat", created}; the job (create it, or update with ifVersion) = {status: "applied", applied_on,
   method, method_note}; and if a pool CV was sent: cv_pool/<id> (ifVersion) = used_by + "app-<job id>", status
   "used", used_on (if empty), updated.
5. One line back: "Logged: <title> · <company> · <where> · <date>. The pipeline will skip this job if it finds it again."
