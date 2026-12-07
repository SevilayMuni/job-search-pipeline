---
name: add-job
description: Adds a job the user found to their Job Search HQ inbox from the chat - pasted posting text, or a link read once (LinkedIn jobs only as pasted text, with how they are applied to). Use when the user says "add this job", "score this posting", "I found a job", or pastes a job ad. The same can be done in HQ's "Add a job" tab.
argument-hint: "[link or pasted posting text]"
---

# Add a job to HQ

Read `${CLAUDE_PLUGIN_ROOT}/references/governance.md` and `${CLAUDE_PLUGIN_ROOT}/references/records.md`.
Find the user's HQ (list_artifacts, query "Job Search HQ", their own); none → offer the setup skill.

1. **Get the full posting.**
   - Pasted text: use it as given.
   - A linkedin.com link: never open it, in any tool or browser. Ask the user to paste the posting text (title,
     company, location, full description) and how LinkedIn shows the apply button: **Easy Apply** or **Apply** to an
     external site (ask for that link if they have it). Record `apply_type` "easy_apply", "external" or "unknown".
   - Any other link: read it once with the web fetch tool. Blocked, login, or no full description → do not retry with
     another tool; ask the user to paste it.
   - Never judge a job by its title alone. If the user already applied, use log-application instead.
2. **Duplicates.** db_query jobs where company == <company>; for each, compare with
   `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/dedupe.py" keys "<company>" "<title>" "<location>"` against the same keys of
   the saved job. On a match, tell the user which job it is and stop.
3. **Save** in ONE db_write: postings/<id> = {markdown, saved_on, source, url} and inbox/<id> = {source ("manual" or
   "linkedin-paste"), title, company, location, url, apply_type (LinkedIn only), apply_url (if external), posted
   (if known, else today), found (today), posting_doc: "postings/<id>", added_by: "chat"}, where
   id = `<source>-<company-title slug>-<YYYYMMDD>`.
4. Tell the user it will be scored at the next Score run, or offer to run score-jobs now.
