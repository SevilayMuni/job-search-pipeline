# job-search-pipeline (plugin)

The plugin itself. The repository README explains the design; this page is the quick reference.

**What a user gets:** their own **Job Search HQ** (a private claude.ai page with a database: Ready to apply, All jobs,
Add a job, Applied, CV pool, Runs, Profile & settings), scheduled **Find** and **Score & CVs** runs that read their
instructions from HQ, a read-only **watchdog**, and these skills for the chat:

| Skill | Run as | What it does |
| --- | --- | --- |
| setup | `/job-search-pipeline:setup` | Builds your profile and rules, creates your HQ and its scheduled tasks; upgrades an HQ after a plugin update |
| add-job | `/job-search-pipeline:add-job` | Adds a posting you found (paste text or a link) to HQ's inbox |
| find-jobs | `/job-search-pipeline:find-jobs` | Runs the Find stage now |
| score-jobs | `/job-search-pipeline:score-jobs` | Runs Score & CVs now |
| tailor-cv | `/job-search-pipeline:tailor-cv` | Builds or rebuilds one job's CV through the full quality gate |
| apply | `/job-search-pipeline:apply` | Fills forms in your browser; submits only after your yes (you start it; Claude never does) |
| log-application | `/job-search-pipeline:log-application` | Records an application you made yourself, e.g. LinkedIn Easy Apply |
| pipeline-status | `/job-search-pipeline:pipeline-status` | Status, run review, weekly summary |

Folders: `hq/` (the HQ page, its starting configuration, the stage instructions and the scheduled-task prompts),
`scripts/` (CV builder, CV check, duplicate check, HQ helpers; Python 3.9+, `pip install reportlab pdfplumber pypdf`),
`references/` (governance rules and the HQ data model), `examples/` (a fictional persona used by the tests).

Requirements: a paid Claude plan with plugins and artifacts; scheduled tasks for unattended runs; optionally a
job-board connector and a browser connector (see `CONNECTORS.md`).

## Install

In Claude Code:

```
/plugin install job-search-pipeline --marketplace SevilayMuni/job-search-pipeline
```

On claude.ai or in the desktop app: Customize → Plugins → Add → upload this folder as a zip, or add the GitHub
repository as a marketplace. Then run `/job-search-pipeline:setup`.
