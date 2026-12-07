---
name: tailor-cv
description: Builds or rebuilds the CV for one job in the user's Job Search HQ, in the chat - fresh from the master profile, through the evidence table, the deterministic CV check, the independent HR review and the final claim check, then stored in HQ's CV pool. Use when the user says "rebuild the CV for X", "make a CV for this job", "fix the CV for X", or when a job's CV is stale or failed.
argument-hint: "[company and job title, or job id]"
---

# Tailor one CV now

Read `${CLAUDE_PLUGIN_ROOT}/references/governance.md`. The method is the same as the scheduled Score stage, so
read it from HQ rather than from memory.

1. Find the user's HQ (list_artifacts, query "Job Search HQ", their own); find the job (db_query jobs by id, or by
   company and title). It must have a score; a job that was never scored goes through score-jobs first.
2. If the user reports a problem with the current CV, note it: it is a constraint on the new draft (within the profile).
   A wanted change that the profile cannot support is explained, not written.
3. db_get system/prompt_score and follow its step 0 "Load the code" and config reads, then its **step 3** for this one
   job only (evidence table, draft, check, HR review, no-regression, claim check, POOL SAVE with built_by "chat", log
   to a run with stage "score" and the note "manual CV from chat"). Skip steps 1, 2 and 4.
4. Tell the user the result in two lines: PASS and saved (with the HR shortlist verdict), or why it could not pass.
   A CV already sent with an application is never replaced: the new one gets a new pool id and the old one stays locked.
