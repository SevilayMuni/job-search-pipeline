---
name: score-jobs
description: Runs Stage 2 (Score & CVs) of the job-search pipeline now, outside the schedule - reads every posting in the user's HQ inbox in full, decides eligibility, scores fit and tailors fact-checked CVs for the jobs that fit. Use when the user says "score the jobs now", "process my inbox", "build CVs now".
---

# Run the Score & CVs stage now

The instructions live in the user's HQ (system/prompt_score), so scheduled and manual runs follow the same version.

1. Find the user's HQ: list_artifacts with query "Job Search HQ", their own. None → offer the setup skill and stop.
2. If a scheduled task named "Job Search — 2 Score & CVs" exists and a tool can start it now, prefer that. Tell the
   user it has started and that results appear in HQ.
3. Otherwise run it here: db_get system/prompt_score, write its `markdown` unchanged to prompt.md, read all of it, and
   follow it exactly, with this note on top: "Manual run started from chat."
