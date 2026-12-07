---
name: find-jobs
description: Runs Stage 1 (Find) of the job-search pipeline now, outside the schedule - searches the configured job board and saves new candidate postings to the user's Job Search HQ. Use when the user says "find jobs now", "run the job search now", "search for new postings".
---

# Run the Find stage now

The Find instructions live in the user's HQ (system/prompt_find), so scheduled and manual runs always follow the same
version.

1. Find the user's HQ: list_artifacts with query "Job Search HQ", their own. None → offer the setup skill and stop.
   Several → ask which.
2. If a scheduled task named "Job Search — 1 Find" exists and a tool can start it now, prefer that (it has the
   job-board connector attached). Tell the user it has started and that results appear in HQ.
3. Otherwise run it here: db_get system/prompt_find, write its `markdown` unchanged to prompt.md, read all of it, and
   follow it exactly as the task, with this note on top: "Manual run started from chat."
