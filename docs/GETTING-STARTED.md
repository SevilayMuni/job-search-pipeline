# Getting started

About 45 minutes for the first setup. You need a paid Claude plan (plugins and artifacts), the Claude desktop app,
and your CV (PDF or Word).

## 1. Install (2 minutes)
Install the plugin in one of these ways:
- **Claude app**: download the plugin from this repository, then **Customize → Plugins → Add → Upload plugin**, or
  add this repository as a marketplace there.
- **Claude Code**: `/plugin install job-search-pipeline --marketplace SevilayMuni/job-search-pipeline`

## 2. Set up (30 minutes)
Open the **Cowork** tab, start a new task, attach your CV and type `/job-search-pipeline:setup`.
- Claude builds your profile from your CV. **Check it carefully**: every CV it ever writes uses only these facts.
- It asks about roles, where you live, where you'd work, work mode, seniority, job type, languages, visa needs,
  and an optional stricter bar for jobs that need relocating. Say "skip" to anything you'd rather not answer.
- It asks which job board to use. If you haven't connected one yet, say "none for now" (see step 5).
- It shows what your CVs will and won't say. Correct anything wrong.
- It gives you a link to **your Job Search HQ**. Open it and press **Install pipeline files**, then tell Claude "done".
- It offers to schedule automatic runs. Say yes, or "not now" and run them yourself (step 4).

## 3. Your HQ

![Job Search HQ, All jobs tab (fictional demo data)](images/hq-all-jobs.png)

| Tab | Use it to |
| --- | --- |
| Ready to apply | See jobs with a checked CV; download the CV, mark applied, or skip |
| All jobs | See every job, its score and why; paste a link for a posting that couldn't be read |
| Add a job | Paste a posting you found yourself, LinkedIn included |
| Applied | Track status (interviewing, offer…), see the posting and the CV you sent; log applications you made yourself |
| CV pool | Every CV that passed the checks; sent CVs are locked |
| Runs | What each run did, with its process log |
| Profile & settings | Edit your profile and thresholds |

## 4. Everyday use
| You want to | Do this |
| --- | --- |
| Find new jobs now | `/job-search-pipeline:find-jobs` (or wait for the scheduled run) |
| Score jobs and build CVs now | `/job-search-pipeline:score-jobs` |
| Add a job you found | HQ → **Add a job**, or `/job-search-pipeline:add-job` |
| Apply | `/job-search-pipeline:apply`: it fills forms in your browser and **submits only when you say yes** |
| Record a job you applied to yourself (e.g. LinkedIn Easy Apply) | HQ → Ready to apply → **Mark applied**, or `/job-search-pipeline:log-application` |
| Fix or rebuild one CV | `/job-search-pipeline:tailor-cv` and name the job |
| See how things are going | Open HQ, or `/job-search-pipeline:pipeline-status` |
| Find out what went wrong in a run | `/job-search-pipeline:pipeline-status review`: reads the run logs and suggests fixes |

## 5. Add or change a job board later
Connect the board's connector (Customize → Connectors), then type `/job-search-pipeline:setup add a job board`.
Claude drafts your searches for it and shows them for your approval. Without a connector you can still add jobs by
hand in HQ; LinkedIn jobs are only ever added that way.

## Good to know
- Read every CV before you send it. The checks catch invented facts, but you know your story best.
- A job below your threshold is not lost: it's in **All jobs** with its score and the reason.
- Your HQ is private to you. Delete it from your artifacts at any time; nothing else is stored.
