# Case study: five weeks of a real deployment

The pipeline in this repository is the generalized version of one I built and ran for my own job search, from late
October to early December 2026. It ran as scheduled tasks on Claude, three days a week: a Find stage early in the
morning and a Score & CV stage later the same day, plus a catch-up run and two read-only watchdogs. Applying was always
done with me in the chat. Figures below come from the run records; employers, roles and personal details are left out.

## Numbers

| Measure | Value |
| --- | --- |
| Period | 29 Oct – 3 Dec 2026 (15 run records) |
| Search calls | 3,366 (about 160–390 per complete Find run) |
| Candidates saved after recency and duplicate filtering | 527 |
| Postings read in full and scored | 496 |
| Not eligible (language, work authorization, location) | 57 (11%) |
| Below the fit threshold | 353 (71%) |
| Reached "CV ready" | 91 (18%) |
| Duplicates caught at scoring time | 16 |
| Runs cut off | 2: one stopped by a usage limit before its first search; one stopped on purpose after 76 searches when its context grew too large. Both were resumed by the next run. |
| Applications submitted without my approval | 0 |

The 18% ready rate is the point, not a weakness: most postings that a broad search returns are not a fit, and the
pipeline spends CV-building effort only on the ones that are.

## What broke, and the safeguard each failure produced

| What happened | Safeguard now in the plugin |
| --- | --- |
| An early run did all its searching, then hit a usage limit before saving: everything was lost. | **Save as you go**: each search, scored job and CV is written the moment it is done. Runs record their progress in HQ, and the next run resumes cut-off work. |
| Searching and scoring in the same usage window risked a limit stopping work mid-run. | **Separate stages** with separate schedules; the scoring stage exits at once when there is nothing to do. |
| Duplicates slipped through when the model compared postings by eye (same job, places listed in another order). | **`dedupe.py`**: two duplicate keys per posting (first city, and the set of places in any order). The model pipes candidates in and follows the verdicts. |
| The job board's date filter returned postings older than asked. | The script applies its own **recency window** from the real posted date. |
| Times written by the model can be estimates, which made run durations unreliable. | **Times come only from the system clock** (scripts print them). |
| Status labels drifted ("applied" written where an application status was expected; free text in method fields). | **An allowed-values list** (`config/vocab`): every status is checked by script before it is written, and the HQ page flags any unknown value. |
| A rebuilt CV is a different file from the one that was sent, so "which CV did they get?" had no reliable answer. | **CV pool**: each passing PDF is stored once with its sha256; uploads use only the retrieved, verified file; a sent CV is locked. |
| Some ATS-style PDF readers read the bullet character as `(cid:127)`. | **Embedded TrueType font** and an **ATS parse test** that reads every PDF with 2–3 independent text readers and fails on lost, scrambled or unmapped text. |
| A self-review passed 7 of 9 CVs unchanged; an achievement attached to the wrong client and an unsupported skill level got through; PDF metadata keywords overclaimed. | **Evidence table** before drafting (stated / inferred / gap), an **independent HR-reviewer agent**, and new **deterministic rules**: keywords must be visible in the text, no proficiency levels, every number must exist in the profile. |
| Very short postings (a few vague requirements) scored too high. | **Short-posting rule**: score must-haves against the listed duties instead. |
| Splitting keyword searches cost up to 10 extra calls each and found nothing new; a long keyword list mostly returned nothing. | Search lists are **pruned from the run logs**: keyword searches are never split, and searches that never find anything are dropped. |
| A scheduled run reported success but had done nothing. | The **watchdog checks the data** (cut-off runs, inbox backlog, missing runs, invalid records), not only the task status. |
| Long runs forgot rules mid-way as context was compressed. | A short **rules card** written at the start and re-read at every group boundary. |
| Instructions and code copied into several scheduled tasks had to be kept in sync by hand. | Instructions and scripts live in **one versioned place**, the user's HQ; scheduled tasks only load and follow them, and an upgrade is one fingerprint-checked click. |
| LinkedIn's terms prohibit automated access and scraping extensions. | LinkedIn is **never automated**: its jobs enter only as text the user pastes; Easy Apply jobs are applied to by the user and recorded with `log-application`. |

## What I would tell someone building one

1. Decide early which rules a script checks and which the model judges. Everything checkable by code moved to code
   eventually; it should have started there.
2. Log deviations and unclear cases, not just errors. Most improvements came from reading the `unclear` and
   `self_review` entries.
3. A model reviewing its own output is not a review. An independent reviewer plus deterministic checks caught what self-review missed.
4. Put the human at the irreversible step. Searching, scoring and drafting can run unattended; submitting cannot.
