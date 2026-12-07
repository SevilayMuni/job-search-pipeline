# Architecture

## The pieces

| Piece | Where it lives | Role |
| --- | --- | --- |
| **Job Search HQ** | a private claude.ai page with a database, one per user, created by `setup` | Single source of truth: settings, profile, jobs, postings, CVs, applications, runs and their logs. The page is the dashboard: Ready to apply, All jobs, Add a job, Applied, CV pool, Runs, Profile & settings. |
| **Stage instructions** | `hq/system/prompt_find.md`, `prompt_score.md`, `prompt_watchdog.md` → copied into HQ as `system/prompt_*` | What each unattended run does, step by step. |
| **Scripts** | `scripts/` → copied into HQ as `system/code_*` | Deterministic steps: duplicate and recency checks, CV builder, CV quality gate, label checks, fingerprints. |
| **Scheduled tasks** | the user's Claude account | Short loaders (`hq/scheduled/*.md`): read the instructions from HQ and follow them. Find, Score & CVs, a catch-up Score, a read-only watchdog. |
| **Skills** | `skills/` in the plugin | What the user runs in chat: setup, add-job, find-jobs, score-jobs, tailor-cv, apply, log-application, pipeline-status. |

```mermaid
flowchart TB
    subgraph Plugin["Plugin (GitHub)"]
        SK[skills] --- BUN["HQ bundle: page + system files"]
    end
    subgraph HQ["Each user's Job Search HQ (claude.ai)"]
        PAGE[HQ page]:::p
        DB[("database: config · system · inbox · jobs · postings · cv_pool · applications · runs")]
        PAGE <--> DB
    end
    BUN -- "setup publishes" --> PAGE
    PAGE -- "Install / Update pipeline files (fingerprint-checked)" --> DB
    T1["scheduled: Find"] -- "loads system/prompt_find + code" --> DB
    T2["scheduled: Score & CVs"] -- "loads system/prompt_score + code" --> DB
    W["scheduled: watchdog (read-only)"] -.-> DB
    SK -- "apply · add-job · log-application · status" --> DB
    classDef p fill:#ffe600,color:#111
```

## Why the instructions and scripts live in HQ

Scheduled tasks run in fresh cloud sessions. Keeping their instructions and scripts in the user's HQ means:
- **one copy**: the scheduled task, a manual run and the `tailor-cv` skill all read the same version;
- **no drift**: each run writes the scripts to disk unchanged from HQ, and logs the instruction version it followed;
- **safe upgrades**: the HQ page carries the files of its plugin version; pressing *Update pipeline files* copies
  them into the database after checking each file's sha256, and never touches the user's data or settings;
- **no code through the chat**: setup never asks Claude to retype scripts into the database.

## Data model

One document per record; full field list in
[`references/records.md`](../plugins/job-search-pipeline/references/records.md).

```text
inbox/<id> ──Score──▶ jobs/<id> ──CV gate──▶ cv_pool/<pool id> (+ asset PDF, cv_data/<pool id>)
   ▲   ▲                  │ status: cv_pending → ready → applied | skipped
 Find  Add a job          └──apply / Mark applied / log──▶ applications/app-<id>   (CV locked: used_by)
runs/<RUN> + runs/<RUN>/log/<seq>   ← every run, as it happens
```

```mermaid
stateDiagram-v2
    [*] --> inbox
    inbox --> not_eligible
    inbox --> below_threshold
    inbox --> needs_manual_check
    inbox --> cv_pending
    needs_manual_check --> cv_pending: user pastes a link
    cv_pending --> ready: CV passes the gate, stored in the pool
    ready --> cv_pending: flagged stale, rebuilt
    ready --> applied: user approves the submission
    ready --> skipped
```

## Design decisions

- **Stages are separate scheduled tasks.** Each can fail without taking the others down; Find never loads the profile,
  so long unattended runs keep a small context. Spacing Find and Score apart spreads usage across limit windows.
- **Scripts own every rule code can check**: recency, duplicates, labels, CV facts and parseability, file identity.
  The model reads postings, scores against a rubric, drafts and reviews.
- **Two-layer CV review**: the deterministic gate, an independent reviewer agent, the gate again, then a claim check.
- **Save as you go**: every unit of work is written to HQ at once, which is what makes resuming a cut-off run possible.
- **Configuration over code**: everything specific to one person is in HQ's config documents; the code is the same for everyone.
- **Private by default**: the database rule lets only the owner and editors read or write, even if the page is shared.
- **Tool categories, not products**: the job board and browser are whatever the user connects (`CONNECTORS.md`).

## Extending it

- New job source: connect it and describe its filters in `config/settings → search.groups`.
- New CV rule: add it to `check_cv.py` behind a key in `config/cv_rules`, with a test in `tests/`.
- New status: add it to `config/vocab` first; the runs refuse it until then, and the HQ page shows it as Unknown.
- Changed instructions: edit `hq/system/*.md`, raise the plugin version, republish the bundle, press *Update pipeline files*.
