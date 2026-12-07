# Customizing

`setup` fills these in with you. They are documents in your Job Search HQ's database (`config/…`). The profile,
the threshold and the HQ subtitle can be edited on the HQ page (Profile & settings); for the rest, ask Claude in a
chat ("in my Job Search HQ, add Germany to my markets"). This page is the reference for every key.

## config/profile: the single source of facts
Write every role, project, result and tool once, in detail. CVs select from it; they never add to it.
- Numbers must be written exactly: `check_cv.py` fails any number on a CV that is not in the profile.
- `## Skills Inventory`: one category per line, `Category: term, term`. A posting keyword that appears here but not on
  the CV fails the gate, so list only what you can evidence.
- `[CONFIRM]` marks a fact you have not verified; it is never used.
- `## Standard Application Answers`: used on forms only when asked, always shown to you before submitting.
- `## Voice`: written by `apply` after it has learned from your edits.

## config/settings
| Key | Meaning |
| --- | --- |
| `hq_subtitle` | The line under your HQ's title. |
| `target_roles` | Job families. Scoring judges what a job does, not its title. |
| `home_location` | Where you live now. A job needs relocation when it is not there and not remote. |
| `locations[]` | `{name, search_value, needs_sponsorship, work_modes, notes}` per market; `work_modes` = the modes you accept there (remote, hybrid, onsite). |
| `remote_rule`, `language_rule`, `languages_spoken`, `work_authorization` | Eligibility, in plain words the model applies. |
| `search.seniority_levels`, `search.employment_types` | The levels and contract types you want; passed to the job board as filters, and a posting clearly outside them is not eligible. |
| `search.extra_industries` | Optional industries for extra searches: they add coverage, never narrow the search. |
| `search.lookback_days`, `search.max_age_days` | Find window; score-time age limit (jobs you add by hand are exempt). |
| `search.fixed_filters`, `search.groups[]` | The job-board searches, in run order. Prune with the run logs. |
| `scoring.rubric`, `threshold` | Fit score weights and the bar for building a CV. |
| `scoring.relocation_threshold` | Optional stricter bar for jobs that need relocation (also editable on the HQ page). |
| `scoring.years_rule`, `scoring.short_posting_rule` | Exceptions described in the score-jobs skill. |
| `cv.cap_per_run`, `cv.hr_review`, `cv.file_prefix` | CVs per run; independent review on/off; file name prefix. |
| `runs.lock_hours`, `runs.inbox_alert`, `runs.max_days_without_find` | Lock and watchdog thresholds. |
| `dedupe.extra_region_words` | Country or region names in your markets that the duplicate check should not treat as cities. |

## config/cv_rules (enforced by check_cv.py)
| Key | Meaning |
| --- | --- |
| `candidate_name` | Exactly as on every CV and in the PDF metadata. |
| `max_pages`, `summary_max_words`, `bullet_warn_words`, `headline_one_line` | Length limits. |
| `headline_seniority_words` | Words the headline may not use (no claiming a level you were not hired at). |
| `headline_title_terms_from_profile`, `generic_title_terms` | A product or system named in the headline must be in your profile. |
| `banned_phrases` | Clichés that fail the CV. |
| `tools_not_held` | Tools postings often ask for; one appears on a CV only if your profile has it. |
| `level_words`, `level_words_allowed_in` | Skill-level words that fail the CV (state levels on forms instead). |
| `fixed_titles[]` | `{org_contains, title}`: titles never reworded. |
| `required_entries[]` | Entries on every CV, e.g. a study period covering a timeline gap, with position rules. |
| `pinned_last_bullet[]` | e.g. a publication link always last in a research role. |
| `projects` | Min/max projects, reason required above the minimum, bullets, a number in each. |
| `conditional_terms[]` | Terms allowed only when the posting or role matches a pattern (e.g. client names only on industry CVs). |
| `must_accompany[]` | When one term appears, another must too (e.g. a rating's name next to its medals). |
| `keywords_backed_by_text`, `numbers_from_profile`, `skills_inventory_heading` | Switches for the core fact checks. |

## config/cv_playbook
The drafting and review method in prose. Change it freely; raise `playbook_version` in config/settings so every CV
records the version that built it.

## config/vocab
Allowed statuses and methods. The runs refuse anything else and the HQ page shows it as Unknown, so add a value here
before using it.
