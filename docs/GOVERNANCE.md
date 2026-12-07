# Governance

The rules every stage follows are in
[`references/governance.md`](../plugins/job-search-pipeline/references/governance.md), and the stage instructions
repeat the ones that matter to them. This page explains how each rule is enforced, and is honest about which ones
rest on instructions alone.

## Enforcement levels

- **Code**: a script or the HQ page refuses the action or fails the check. The model cannot talk its way past it.
- **Code-assisted**: a script gives the verdict or the only valid input; the instruction is to follow it.
- **Instruction**: the skill or stage instructions say what to do; adherence is checked through the run log.

| Rule | Level | How |
| --- | --- | --- |
| CV facts: every number in the profile; tools not held trapped; no skill levels; keywords visible; fixed titles, required entries, conditional terms | Code | `check_cv.py`; a CV that fails is never stored |
| CV is machine-readable (ATS) | Code | multi-reader parse test in `check_cv.py` |
| The CV a user downloads or uploads is exactly the one that passed | Code | sha256 stored with each CV; the HQ page refuses a download that does not match; `apply` compares before uploading |
| A sent CV is never altered or deleted | Code-assisted | the HQ page offers no delete for a CV with `used_by`; runs write a new pool id instead of overwriting |
| Statuses and methods only from the allowed list | Code-assisted | `hq_tools.py vocab` before every write; the HQ page marks unknown values and refuses to write them |
| Recency window and duplicates | Code-assisted | `dedupe.py` verdicts; the runs act on them |
| One run per stage at a time; cut-off runs detected and resumed | Instruction + watchdog | lock check in step 0 of each stage; the read-only watchdog reports runs left running |
| The scheduled runs follow exactly the installed instructions | Code-assisted | loaders write the instructions unchanged from HQ, read every line, log their version and sha256; failures write an `alerts` document |
| Pipeline files are not corrupted in transit | Code | the HQ page checks each file's sha256 before installing it |
| Real timestamps | Code-assisted | scripts and the system clock provide every time |
| No submission without explicit approval | Instruction + platform | `apply` cannot be started by Claude on its own (`disable-model-invocation`); it stops before Submit; scheduled runs never apply; the browser tool's permission prompts add a second layer |
| No accounts, passwords, opt-ins | Instruction | the review list shows every box left unticked before the user approves |
| No workarounds for blocked sites; LinkedIn never automated | Instruction | logged as `error` / `deviation`; visible in HQ's Runs tab |
| A job applied to outside the pipeline is never proposed again | Code-assisted | it is recorded as an applied job; `dedupe.py` treats any reappearance as a duplicate |
| Facts only from the profile (judgement cases) | Instruction + review | evidence table, independent reviewer, final claim check, then `check_cv.py` |
| Personal data stays private | Platform | HQ is private to its owner; its database rule allows only the owner and editors, even if the page is shared |

## Why the human stays at the submit step

Searching, scoring and drafting are reversible: a bad score or a weak draft costs nothing until it is sent. Submitting
is not reversible, it speaks for the candidate, and forms often contain legal declarations and consent boxes. The
pipeline therefore automates everything up to that point and nothing beyond it.

## Auditing a run

Every run writes `runs/<RUN>` and its log as events happen: errors, deviations, unclear cases, observations and a
candid self-review. Read them in HQ's **Runs** tab, or ask `/job-search-pipeline:pipeline-status review` for a summary
with at most five concrete proposals. Proposals are never applied automatically.
