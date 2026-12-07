# Changelog

## 2.2.1 (2026-12-07)
- HQ page: the pipeline-files check compares each file's fingerprint by name, so an installed HQ no longer asks for an update it does not need (the database stores the list in a different order)
- README and getting-started guide show screenshots of a demo HQ with fictional data
- HQ page: All jobs opens on every status instead of Ready only; status menus and tags no longer stretch to the row height

## 2.2.0 (2026-12-07)
- Getting started guide (docs/GETTING-STARTED.md), linked from the top of the README
- setup can add or change a job board on an existing HQ ("/job-search-pipeline:setup add a job board")
- Tested end to end on a second account: install, setup, HQ, add a job, scoring (qualified and underqualified postings), CV accuracy, and search

## 2.1.0 (2026-12-03)
- setup asks, in plain words: where the user lives, work mode for each place, seniority, employment type, a stricter threshold for jobs that need relocation, and optional industries for extra searches
- Find passes these as job-board filters; Score marks jobs outside them not eligible and applies the relocation threshold
- CV rules are worked out from the profile and shown as a plain summary to confirm, instead of being asked as rules
- HQ page: relocation threshold in Profile & settings

## 2.0.0 (2026-12-03)
The pipeline now runs on a Job Search HQ per user, like the original deployment.
- setup creates the user's own HQ (a private claude.ai page with a database) and its scheduled Find, Score & CVs and watchdog tasks
- HQ page: Ready to apply, All jobs, Add a job, Applied, CV pool, Runs (process logs), Profile & settings
- Stage instructions and scripts live in HQ; scheduled tasks are short loaders; "Install / Update pipeline files" copies them in with fingerprint checks
- CV downloads and uploads are checked against the stored sha256; sent CVs are locked
- Removed the local-folder workspace, its validation hook and its scripts

## 1.1.0 (2026-12-03)
- LinkedIn Easy Apply handling: add-job records how a pasted LinkedIn job is applied to; score-jobs routes Easy Apply jobs to the user; apply hands over the checked CV instead of opening LinkedIn
- New log-application skill and `log_application.py`: records applications made outside the pipeline so the job is never proposed again

## 1.0.0 (2026-12-03)
First public release: the generalized version of a pipeline run privately from October to December 2026.
- Skills: setup, add-job, find-jobs, score-jobs, tailor-cv, apply, pipeline-status
- hr-reviewer agent; record-validation hook
- Scripts: dedupe, build_cv, check_cv (config-driven rules + ATS parse test), cv_pool, validate, runlog, status, init_workspace
- Fictional example persona and end-to-end tests
