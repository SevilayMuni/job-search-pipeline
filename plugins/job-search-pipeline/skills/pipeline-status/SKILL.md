---
name: pipeline-status
description: Reports the state of the user's job-search pipeline from their Job Search HQ - jobs by status, the ready queue, recent runs and their problems - and reviews run logs for mistakes and improvements. Use when the user asks "how is my job search going", "pipeline status", "check the last run", "what went wrong", "weekly summary".
argument-hint: "[review | weekly]"
---

# Pipeline status and run review (read-only)

Find the user's HQ (list_artifacts, query "Job Search HQ", their own). Read only; change nothing.
Never print whole collections: query what you need with filters and limits.

## Default: status
Counts of jobs by status (db_query per status, or a listing summarised with python), the top 5 ready jobs
(score · title · company · city · apply route), applications by status, the latest Find and Score runs (status,
summary, minutes), and problems: a run still "running" after 3 hours, a failed or cut-off run not followed by
another, an inbox above settings.runs.inbox_alert, alerts from the last day, jobs stuck in cv_pending with a
cv_issue. For each problem say what it means and the one action that fixes it. Mention that HQ shows the same live.

## `review`: what went wrong and what to improve
Read the latest run of each stage and its log (runs/<RUN>/log). Group the entries: error, deviation, unclear,
observation, self_review. Report what failed and why; where the instructions were unclear and what was decided;
data surprises with numbers; searches that never find anything; score/shortlist mismatches. End with at most five
concrete proposals, each naming what to change (config/settings, config/cv_rules, config/cv_playbook, the profile,
or system/prompt_find or prompt_score). Do not apply them: the user decides, and any change to system/ documents is
shown to them first.

## `weekly`
The last 7 days: jobs found, scored, ready, applied, skipped, by market; application outcomes; run time.
