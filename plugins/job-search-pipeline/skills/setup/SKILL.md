---
name: setup
description: Sets up the job-search pipeline for a new user - builds their master profile and rules, creates their own Job Search HQ (a private claude.ai page with a database) and its scheduled Find, Score & CVs and watchdog tasks. Use when the user says "set up my job search", "install the pipeline", "create my Job Search HQ", or when another job-search skill finds no HQ. Also adds or changes a job board later ("add a job board", "I connected a job board") and upgrades an existing HQ after a plugin update.
argument-hint: "[CV files, or: add a job board | upgrade]"
---

# Set up the pipeline and the user's Job Search HQ

Read `${CLAUDE_PLUGIN_ROOT}/references/governance.md` first. Speak in plain language: no file paths, JSON or tool
names unless the user asks. The profile you build is the only source of facts for every CV, so completeness and
truth matter more than speed. `S` means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts`.

Before anything else, check this session can create a Job Search HQ: it needs the artifact tools (list_artifacts,
publish_files or publish_version, declare_capabilities, db_write). If they are missing, say that HQ needs Claude on
claude.ai or the Claude desktop app with artifacts turned on, and stop. If an HQ already exists (list_artifacts,
query "Job Search HQ", the user's own), do not create a second one: if the user asks to add or change a job board
(or says they connected one), go to section 7; otherwise offer to **upgrade** it (section 6).

## 1. The master profile
- Read every CV, LinkedIn export, portfolio or notes the user gives ($ARGUMENTS or attachments). Otherwise interview
  them section by section, following `${CLAUDE_PLUGIN_ROOT}/hq/seed/config/profile.md`.
- For every role and project capture scope, tools, methods, data sizes, stakeholders and measured results, with
  numbers exactly as the user states them. Two sources disagree, or a fact is vague → ask; until answered mark it `[CONFIRM]`.
- Fill the Skills Inventory with every tool and method the sections evidence. Fill Standard Application Answers only
  with what the user gives; never suggest a salary.
- Show a short summary (sections, counts, every `[CONFIRM]` line) and ask for corrections. Save it as profile.md.

## 2. Search, eligibility and scoring rules
Start from `${CLAUDE_PLUGIN_ROOT}/hq/seed/config/settings.json`. Ask in plain words, one topic at a time, with
multiple-choice questions where possible (they can always type their own answer):
1. **Roles**: which kinds of jobs they want (job families, not exact titles). → target_roles
2. **Where they live now** (city, country). → home_location, timezone
3. **Where they want to work**: countries or cities, and for each one whether they need visa sponsorship there. → locations
4. **Work mode for each place**: remote, hybrid, on-site, any combination per place (for example on-site only at
   home, remote or hybrid abroad). → locations[].work_modes; remote_rule (which remote jobs count, e.g. "remote in Europe")
5. **Seniority**: no experience required, entry, mid, senior (several allowed). → search.seniority_levels
6. **Employment type**: full-time, part-time, contract, internship (several allowed). → search.employment_types
7. **Languages** they can work in, and their **work authorization** in plain words. → languages_spoken, work_authorization
8. **A stricter bar for jobs that need relocation**: explain that every job gets a fit score from 0 to 100 and a CV is
   built from 70 up; offer to require more (for example 80) for jobs that would mean moving (not where they live,
   and not remote), since those cost more to pursue. → scoring.relocation_threshold (null for no difference)
9. **Industries for extra searches** (optional): explain these add searches in sectors where their background is
   strongest; they never narrow the search, which covers every industry anyway. → search.extra_industries
10. A one-line subtitle for their HQ. → hq_subtitle
Job source: check which connected tools can search job postings (`${CLAUDE_PLUGIN_ROOT}/CONNECTORS.md`). With one,
draft `search.groups`: per place, department or category browses and keyword searches for their roles, one search per
extra industry, each with that tool's own filter names, passing the seniority levels, employment types and work modes
as its filters where it has them. Show the list in plain words and let them add or remove searches. With none, say the
pipeline still works with jobs they add in HQ's "Add a job" tab, and a connector can be added later.
Keep the default scoring rubric and threshold unless they ask; explain each in one sentence. Save as settings.json.

## 3. CV rules (worked out, then confirmed)
Do not ask the user to write rules. Build cv_rules.json from `${CLAUDE_PLUGIN_ROOT}/hq/seed/config/cv_rules.json`
and the profile: candidate_name = their name exactly as in the profile's contact section; fixed_titles = each job
title in the profile with its employer; remove from tools_not_held every tool the profile contains; add to
required_entries any period the profile marks as one that must always appear (for example a study period covering a
gap); add conditional_terms only for names the profile says may appear only on some CVs (for example client names).
Then show a plain summary and ask them to confirm, for example:
"Your CVs will: show your name as **<name>**; never mention tools you haven't used, such as <two or three tools from
tools_not_held>, even when a job asks for them; never state skill levels like 'advanced' or 'expert'; keep each job
title exactly as in your profile<; plus any required entry or name rule, in plain words>. Is anything wrong, or is
there anything a CV should never say about you?"
Apply what they say, save as cv_rules.json, and mention that the CV playbook (how CVs are drafted and reviewed) is a
default they can change later.

## 4. Create their HQ
1. `S/hq_tools.py" bundle --out ./hq-bundle` (inside the working folder). It holds the HQ page, the stage
   instructions and scripts (system/) and the default vocab and CV playbook (seed/).
2. publish_files: every file in ./hq-bundle with its relative path as `as` (index.html, system/…, seed/…), as a NEW
   artifact titled "Job Search HQ", icon "briefcase". Note the slug and url. It is private to the user.
3. read_declaration, then declare_capabilities with
   {"db": {"rules": [{"path": "", "read": "admin", "write": "admin"}]}, "user": {}, "assets": {}, "downloads": {}}.
   The rule keeps the data readable only by the owner and editors, even if the page is ever shared.
4. `S/hq_tools.py" config --profile profile.md --settings settings.json --cv-rules cv_rules.json --out config_ops.json`
   and send its ops in one db_write (slug; new documents, no ifVersion).
5. Ask the user to open their HQ (give the link) and press **Install pipeline files**. The page copies the stage
   instructions and scripts into its database itself, each checked against its fingerprint, and adds the default
   vocab and CV playbook. No code passes through the chat. When they say it is done, check with db_get system/meta.

## 5. Scheduled tasks
Ask when the runs should happen (default: Find three mornings a week, Score & CVs a few hours later the same days,
a catch-up Score in the evening, and a watchdog after each). `S/hq_tools.py" tasks --hq-url <url> --slug <slug>`
prints the three prompts. Create one scheduled task per prompt with the scheduling tool this session has (search
for it with ToolSearch if it is deferred), using the user's timezone; turn notifications on only for the watchdog.
Attach the job-board connector to the Find and Score tasks. Record the schedule in config/settings (`schedule`,
merge). With no scheduling tool, show the prompts and explain they can run them by hand or schedule them later.
Then offer a first run now, or a test with one job they paste in HQ's "Add a job" tab.

## 6. Upgrade an existing HQ (after a plugin update)
Build the bundle as in 4.1 and republish it to the SAME slug with publish_files (base_version from get_artifact,
mode "replace"). The user's data lives in the database, not in the page files, so nothing is lost. The HQ page then
shows "Update pipeline files": the user presses it and the new instructions and scripts replace the old ones.
Their settings, profile, CV rules, playbook, jobs and CVs are never overwritten.

## 7. Add or change a job board on an existing HQ
1. Check which connected tools can search job postings. None → explain how to connect one (Customize → Connectors;
   `${CLAUDE_PLUGIN_ROOT}/CONNECTORS.md` lists known options) and stop; jobs can still be added in HQ by hand.
2. db_get config/settings. Draft `search.groups` for the new board exactly as section 2 describes, from the saved
   places, work modes, seniority levels, employment types, roles and extra industries; when a board is replaced, drop
   the old board's groups. Show the searches in plain words and let the user add or remove some.
3. Update config/settings (ifVersion) with search.source and search.groups.
4. If scheduled tasks exist, remind the user to attach the new connector to the Find and Score & CVs tasks (or do it
   with the scheduling tool, if this session has one); if none exist, offer to create them (section 5).
5. Offer a first run now with find-jobs.

