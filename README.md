<p align="center"><img src="plugins/job-search-pipeline/.claude-plugin/mohamed-nohassi-2iUrK025cec-unsplash.png" width="346"  length = "256" alt=""></p>

<h1 align="center">Job Search Pipeline</h1>

<p align="center"><b>Search wide, apply selectively.</b><br>
A job-search pipeline for Claude that reads every posting in full, discards the ones that don't fit (82% in real use),
builds a fact-checked CV only for the rest, and never submits an application without your approval.</p>

<p align="center">
<a href="../../actions/workflows/ci.yml"><img src="../../actions/workflows/ci.yml/badge.svg" alt="CI"></a>
<img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT license">
<img src="https://img.shields.io/badge/Claude-plugin-1f4e5f" alt="Claude plugin">
</p>

---

**New here? Start with [Getting started](docs/GETTING-STARTED.md)** (about 45 minutes from install to your first CV).

## Why this exists

A job search is a repetitive pipeline: search the same boards, read hundreds of postings, discard most, rewrite the CV
for the few that fit, fill the same forms. Automating it is easy. Automating it **without** sending spam, inventing
qualifications, or breaking a site's terms is the hard part. Most of the engineering went into that second part.

This repository is the general version of a pipeline I built and ran for my own search. It ships the pipeline, its
governance and its safety checks; each user supplies their own profile and rules.

## What this project demonstrates

- **Pipeline design**: scheduled stages (find, score, tailor) that run unattended, save after every unit of work,
  resume after interruptions, and load their instructions from one versioned place.
- **Governance by design**: a human approval gate at the one irreversible step, explicit rules for what automation
  may never do, and a clear split between rules enforced by code and judgement left to the model.
- **Data quality and verification**: deterministic checks on every CV (facts, numbers, tools, machine readability),
  an independent reviewer, fingerprinted CV storage, checked status labels, and duplicate detection.
- **Operating it, not just building it**: five weeks of real scheduled runs, a process log for every run, a
  watchdog, and a safeguard added for each failure ([case study](docs/CASE-STUDY.md)).
- **Product thinking**: each user gets their own dashboard (Job Search HQ), one-click upgrades, configuration instead
  of hard-coded personal rules, tests in CI, and documentation for users and maintainers.

## What each user gets

**Their own Job Search HQ**: a private claude.ai page with a database, created in their account by the setup skill.

<p align="center"><img src="docs/images/hq-all-jobs.png" width="860" alt="Job Search HQ, All jobs tab: every scored job with its score, apply route and status (fictional demo data)"></p>
<p align="center"><sub>Demo HQ with a fictional persona. Every job is scored and every result is explained: ready, CV pending, below threshold, not eligible, needs a manual check, applied, skipped.</sub></p>

| Tab | What it shows and does |
| --- | --- |
| Ready to apply | Jobs whose CV passed every check, grouped by how to apply; download the checked CV, mark applied, skip |
| All jobs | Every scored job with its score, apply route and status; paste a link for postings that could not be read |
| Add a job | Paste a posting you found (LinkedIn included, as text); the next run scores it |
| Applied | Applications with their status (interviewing, offer…), the saved posting, the CV that was sent; log your own |
| CV pool | Every CV that passed, with its fingerprint; sent CVs are locked |
| Runs | Every run with its process log: errors, deviations, unclear cases, self-review |
| Profile & settings | The master profile every CV is built from, the score threshold, the installed pipeline version |

<details>
<summary><b>More screenshots</b>: Ready to apply, Applied, CV pool, Runs, Profile &amp; settings</summary>

| | |
| --- | --- |
| <img src="docs/images/hq-ready.png" alt="Ready to apply tab"> Ready to apply: a checked CV, the HR-review verdict, Mark applied | <img src="docs/images/hq-applied.png" alt="Applied tab"> Applied: status tracking and logging your own applications |
| <img src="docs/images/hq-cv-pool.png" alt="CV pool tab"> CV pool: every CV that passed the gate, fingerprint-checked on download | <img src="docs/images/hq-runs.png" alt="Runs tab"> Runs: each run with its process log |
| <img src="docs/images/hq-settings.png" alt="Profile and settings tab"> Profile &amp; settings: thresholds, the master profile, the installed pipeline version | |

</details>

**Scheduled runs** that load their instructions from HQ: *Find* (job-board searches), *Score & CVs*, a catch-up, and
a read-only *watchdog* that reports problems. **Skills** for the chat, including `apply`, which fills forms in their
browser and submits only after an explicit yes.

## How it works

```mermaid
flowchart LR
    subgraph Unattended["Scheduled, unattended"]
        F["1 · Find<br/>job-board searches"] -->|inbox| S["2 · Score<br/>eligibility + fit rubric"]
        S -->|cv_pending| T["3 · Tailor CV<br/>evidence table → draft"]
        T --> G{"check_cv.py<br/>deterministic gate"}
        G -->|fail| T
        G -->|pass| R["independent<br/>HR reviewer"]
        R --> G2{"gate again +<br/>claim check"}
        G2 -->|pass| P[("CV pool<br/>sha256, locked once sent")]
    end
    A["Add a job<br/>(HQ tab or chat)"] -->|inbox| S
    P --> AP["4 · Apply<br/>fills forms in your browser"]
    AP --> H{{"You review<br/>and say yes"}}
    H -->|submit| L[("applications")]
    F & S & T & AP -.-> LOG[("run log in HQ")]
    LOG -.-> W["watchdog · Runs tab · review"]
```

| Stage | Decided by a script | Decided by the model | Decided by you |
| --- | --- | --- | --- |
| Find | recency window, duplicates | which results could be target roles | which searches run (settings) |
| Score | duplicates, allowed labels | eligibility, fit score against a fixed rubric | rubric, threshold, markets, languages |
| Tailor | facts, numbers, tools, structure, ATS parsing, fingerprints | drafting from an evidence table; independent review | your profile, CV rules, playbook |
| Apply | which exact CV file is uploaded | form filling, answer drafts | **every submission**, accounts, sign-ins, CAPTCHAs |

## Results from the real deployment

Five weeks of scheduled runs (29 Oct – 3 Dec 2026) on my own search, anonymized:

| | |
| --- | --- |
| Search calls made | **3,366** across 15 run records |
| Candidate postings saved | **527** (after recency and duplicate filtering) |
| Postings read in full and scored | **496** |
| Reached "CV ready" | **91** (18%): 353 below threshold, 57 not eligible |
| Applications submitted without approval | **0**, by design |

[docs/CASE-STUDY.md](docs/CASE-STUDY.md) maps each incident (a run that lost its work at a usage limit, a self-review
that let an invented skill level through, a bullet character that applicant tracking systems read as garbage) to the
safeguard it produced.

## Governance, in brief

- **No submission without an explicit yes**, per job, after a review list of every field, answer and unticked box.
- **No accounts, passwords, opt-ins or workarounds.** Sign-ins and CAPTCHAs go to the user; blocked sites stay
  blocked; LinkedIn is never automated: postings are pasted in, Easy Apply is done by the user and logged in HQ, so
  the job is never proposed again.
- **Facts only from the profile**, enforced twice: an evidence table before drafting, `check_cv.py` after.
- **A reviewer that did not write the CV**, then the deterministic gate again.
- **Scripts over prompts** wherever a rule can be checked by code.
- **Everything is logged as it happens**, and visible in HQ's Runs tab.

Which rules are enforced by code and which by instruction: [docs/GOVERNANCE.md](docs/GOVERNANCE.md).

## Quick start

Requirements: a paid Claude plan with plugins and artifacts; scheduled tasks for unattended runs; optionally a
job-board connector and Claude in Chrome (see [CONNECTORS.md](plugins/job-search-pipeline/CONNECTORS.md)).

```text
/plugin install job-search-pipeline --marketplace SevilayMuni/job-search-pipeline
/job-search-pipeline:setup
```

On claude.ai or in the desktop app you can also add the plugin from Customize → Plugins. `setup` builds your profile
from your CV, records your roles, markets and rules, creates your Job Search HQ, asks you to press **Install pipeline
files** in it, and creates the scheduled tasks. Then:

```text
/job-search-pipeline:apply                 # when HQ shows jobs ready to apply; you approve each submission
/job-search-pipeline:pipeline-status       # or open HQ
```

A CV the pipeline produced for the fictional test persona, which passed the full gate:
[sample PDF](plugins/job-search-pipeline/examples/alex-example/sample-output/AExample-CV-ContosoRetail-DataAnalyst.pdf).

## Make it yours

Configuration, not code. Each user's HQ holds:

| Document | What you decide |
| --- | --- |
| `config/profile` | Every fact about you: the only source for CVs and answers (editable on the HQ page) |
| `config/settings` | Roles, places and work mode for each, seniority, employment type, languages, work authorization, searches, scoring rubric, thresholds (including a stricter one for relocation) |
| `config/cv_rules` | Your name, titles that never change, tools you lack, terms allowed only for some roles |
| `config/cv_playbook` | How a CV is drafted and reviewed |
| `config/vocab` | The allowed statuses and methods |

Step-by-step use: [docs/GETTING-STARTED.md](docs/GETTING-STARTED.md). Every key: [docs/CUSTOMIZING.md](docs/CUSTOMIZING.md). Architecture and data model: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
Scheduling and the loader pattern: [docs/SCHEDULING.md](docs/SCHEDULING.md).

## Repository layout

```text
.claude-plugin/marketplace.json      lets anyone install the plugin from this repository
plugins/job-search-pipeline/
  skills/        setup · add-job · find-jobs · score-jobs · tailor-cv · apply · log-application · pipeline-status
  hq/            index.html (the HQ page) · system/ (stage instructions) · scheduled/ (task prompts) · seed/ (defaults)
  scripts/       build_cv · check_cv · cvfonts · dedupe · hq_tools
  references/    governance rules and the HQ data model
  examples/      "Alex Example", a fictional persona used by the tests
docs/            getting started · architecture · governance · case study · scheduling · customizing
tests/           tests of the scripts, the HQ bundle and the page (run in CI)
```

## Limits and responsible use

- The model drafts and judges; the scripts catch what code can catch. Read every CV before you send it.
- Fit scores are estimates against a rubric, not predictions of hiring outcomes.
- Respect each job board's and employer's terms. Volume is not the goal: the threshold exists so you apply to fewer,
  better-matched roles.
- HQ holds personal data. It is private to you, and its database stays readable only by you and editors you add.

## License and author

MIT. Built by **Sevilay Munire Girgin** ([GitHub](https://github.com/SevilayMuni) ·
[LinkedIn](https://www.linkedin.com/in/sevilay-munire-girgin-8902a7159)).
