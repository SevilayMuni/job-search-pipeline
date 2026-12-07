# Scheduled runs

`setup` creates these as scheduled tasks in the user's Claude account. **Apply never runs on a schedule**: it needs
the user in the chat.

| Task | Suggested timing | What it does |
| --- | --- | --- |
| Job Search — 1 Find | a few mornings a week | Loads `system/prompt_find` from HQ and runs the searches |
| Job Search — 2 Score & CVs | a few hours after Find, same days | Loads `system/prompt_score`: scores the inbox, builds CVs |
| (catch-up) Score & CVs | evening, same days | Same task again; exits at once when there is nothing to do |
| Job Search — watchdog | after each stage's usual finish | Read-only check of runs, inbox backlog and alerts; the only task with notifications on |

Why separate tasks: a run that stops (usage limit, timeout) loses at most one unit of work, and the next run resumes
it. Spacing Find and Score a few hours apart also spreads usage across limit windows.

## The loader pattern

Each task's own prompt is short (`plugins/job-search-pipeline/hq/scheduled/*.md`, filled in by
`hq_tools.py tasks --hq-url … --slug …`). It:
1. reads the stage instructions from HQ and writes them to a file unchanged;
2. reads every line, then follows them exactly, logging the instruction version and sha256;
3. if anything fails, does no work and writes an `alerts` document, which the watchdog reports.

So the instructions are edited in one place (HQ), never in the task, and a scheduled run, a manual run (find-jobs,
score-jobs) and a chat CV rebuild (tailor-cv) always follow the same version.

## Connectors on the tasks

Attach the job-board connector to Find and Score & CVs. The watchdog needs none.
