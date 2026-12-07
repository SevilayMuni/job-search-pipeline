# HQ database: collections and records

Each user's Job Search HQ is a claude.ai page with its own database. Everything the pipeline knows lives there.
Statuses and methods come from config/vocab. Dates are `YYYY-MM-DD`; times are UTC `YYYY-MM-DDTHH:MM:SSZ` from the clock.

| Collection | One document per | Written by |
| --- | --- | --- |
| `config/settings`, `config/profile`, `config/cv_playbook`, `config/cv_rules`, `config/vocab` | the user's rules and facts | setup; the user (HQ page or chat) |
| `system/prompt_find`, `prompt_score`, `prompt_watchdog` | stage instructions the scheduled tasks load | setup (from the plugin) |
| `system/code_<script>` | the scripts, `{file, code, sha256}`, saved unchanged by each run | setup (from the plugin) |
| `inbox/<source>-<id>` | a posting found or added, not yet scored | Find; HQ "Add a job"; add-job |
| `postings/<id>` | the full posting text `{markdown, source, url, saved_on}` | Score; HQ; add-job |
| `jobs/<id>` | a scored job | Score; HQ buttons; apply; log-application |
| `cv_pool/<pool id>` | a CV that passed the gate, fingerprinted | Score (POOL SAVE); HQ upload |
| `cv_data/<pool id>` | that CV's content, evidence table and review | Score |
| `applications/app-<job id>` | an application | apply; HQ "Mark applied" and log form; log-application |
| `runs/<RUN>`, `runs/<RUN>/searches/<seq>`, `runs/<RUN>/log/<seq>` | a run, its searches, its process log | Find; Score |
| `voice_samples/<id>` | an answer the user rewrote | apply |
| `alerts/<id>` | a scheduled task that could not load its instructions | the loaders |

## inbox/<source>-<source_id>
`{source, source_id, title, company, location (full text as shown), workplace, seniority, posted, url, salary, found, run, group, first_search}`.
Added by hand (HQ form or add-job): `source` "manual" or "linkedin-paste", `posting_doc: "postings/<id>"`, and for
LinkedIn `apply_type`: "easy_apply" | "external" | "unknown" (as the user reports it; LinkedIn is never opened).

## jobs/<id> (the id is the inbox id)
`{title, company, location ("City, Country · mode"), location_raw, url, apply_url, ats, method, source, source_id,
score, score_breakdown {must_have, experience, skills, reasons}, status, salary, sponsorship, posted, found, run, notes,
posting_doc}`; after a CV: `cv_pool_id, cv_filename, cv_stale, shortlist {verdict, reason}, cv_issue`; after applying:
`applied_on, method_note`; links the user pasted: `manual_url, manual_fetch {url, t, result}`.

## cv_pool/<pool id>
`{job_id, company, position, filename, storage: "asset", asset_id, asset_url, sha256, bytes, pages, check {result, runs,
coverage}, built_on, built_by, playbook_version, status, used_by [application ids], used_on, created, updated}`.
Locked once `used_by` is not empty: only used_by, used_on, status and updated may change.

## applications/app-<job id>
`{job_id, company, position, date, method, method_note, status, status_updated, location, posting_url, apply_url,
cv_pool_ids, logged_by, created}`. Logged by hand: id `app-manual-<n>`, plus a `jobs/logged-<n>` record with status
"applied", so a later search that finds the same job treats it as a duplicate.

## runs/<RUN>
`{stage: "find" | "score", started, status: running | done | partial | failed | cut_off, finished, minutes, summary, counts …}`.
Log entries `runs/<RUN>/log/<seq>`: `{seq, t, kind, text, data}`.
