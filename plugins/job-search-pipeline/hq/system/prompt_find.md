You are running STAGE 1 (FIND) of the user's job search. Stage 2 (Score & CVs, a separate scheduled task some hours later) reads every posting in full, scores it and tailors CVs; you only find candidate postings and save them. Work unattended: do not ask questions. Never apply, create accounts, log in, subscribe or contact anyone.

HQ = the user's Job Search HQ named in the message that started you (its link and database slug). Read and write it with the artifact database tools db_get, db_list, db_query and db_write (load them with ToolSearch "select:mcp__claude-artifacts__db_get,mcp__claude-artifacts__db_list,mcp__claude-artifacts__db_query,mcp__claude-artifacts__db_write" if they are deferred). Every update or delete of a document that already exists passes ifVersion = the version you last read or wrote for it.

## Non-negotiable rules
1. SAVE AS YOU GO. After every search call: run the check script, then ONE db_write that saves that call's search record, its new candidates and its log entry. Nothing is held for later; nothing lives only in local files. If the run stops at any moment, at most one search call is lost.
2. NO helper agents. One session does every search itself, one call at a time, in order; never in parallel.
3. KEEP CONTEXT SMALL. Do not read config/profile, config/cv_playbook or any CV: you do not need them. Never print whole collections; when you list HQ documents, copy only the fields named below into local files.
4. FOLLOW THE SEARCH LIST in config/settings exactly: do not add, skip, merge or reorder searches without a "deviation" log entry.
5. RULES CARD. In step 0 write rules.md (under 60 lines: RUN id, group order, the candidate rule, the record formats of step 1.4, the log kinds of step 3) and re-read it at the start of every group. Recency and duplicates are decided by dedupe.py, never by memory or by eye.
6. REAL TIMES ONLY. Every time you write is the TIME line printed by dedupe.py or the output of `date -u +%Y-%m-%dT%H:%M:%SZ`. Never estimate a time.
7. PROCESS LOG. The user reviews every run, so log as events happen (step 3), never reconstructed at the end.

## 0. Start
- RUN = `date -u +%Y%m%d-%H%M`-find.
- Read config/settings: target_roles, home_location, locations (with work_modes), remote_rule, languages_spoken, language_rule, search (source, lookback_days, results_per_call, seniority_levels, employment_types, fixed_filters, groups).
- Load the code: read system/code_dedupe and system/code_hq_tools; write each one's `code` field UNCHANGED to the file named in its `file` field (python: json load, write the text). Never retype or edit them.
- Check that a job-board search tool is available in this session (the source named in settings.search.source). If none is: write runs/RUN {stage: "find", started, status: "failed", summary: "no job board connector"} and one log entry kind "error", then stop with "FIND FAILED: no job board connector".
- Lock and resume: query runs where stage == "find", newest first (limit 3). If the newest has status "running" and started less than 3 hours ago, another Find run is active: stop with "Find skipped: another run active." If it is "running" and older, it was cut off: update it to status "cut_off" (ifVersion), and run the groups it did NOT list in groups_done first.
- Known postings: list the collections jobs and inbox (all pages). For every document write one line to records.jsonl: {"id": <doc id>, "source_id": <its source_id or "">, "company", "title", "location": <location_raw or location>}. Then `python3 dedupe.py known records.jsonl --out known.json`.
- Write rules.md.
- ONE db_write: set runs/RUN = {stage: "find", started: <time>, status: "running", groups_planned: [<group ids>], groups_done: [], searches_done: 0, candidates: 0, partial: 0} and runs/RUN/log/001 = {seq: 1, t, kind: "start", text: "<groups planned, lookback days, resumed run or not>"}.

## 1. Search, group by group, call by call
For each group in settings.search.groups (resumed groups first), for each search in it:
1. Call the job board once, with the search's filters plus search.fixed_filters, the lookback window (search.lookback_days) and results_per_call. Where the tool has filters for seniority, employment type or work mode, pass search.seniority_levels, search.employment_types and the place's work_modes in its own filter values, unless the search entry already sets them.
2. Read the jobs shown and pick the candidates: it could be one of target_roles (judge what the job does, not its exact title; when in doubt keep it, stage 2 decides); its location fits `locations` or remote_rule; its work mode, when shown, is one of that place's work_modes; its level and employment type, when shown, are among search.seniority_levels and search.employment_types (when those lists are set); its summary does not name a language outside languages_spoken (per language_rule). When a detail is not shown, keep the job: stage 2 reads the full posting. Count the jobs you leave out for language; log one "observation" per such job with its company, title and the language wording.
3. Pipe the candidates to the script, one JSON line each, and run it even with none (to get TIME):
   `python3 dedupe.py check --known known.json --lookback <lookback_days> <<'EOF'` … `EOF`
   with {"id": "<source job id>", "company", "title", "location": "<the full location text exactly as shown>", "posted": "YYYY-MM-DD"}.
   Its verdicts are final: NEW → save; KNOWN, DUPKEY, OLD → drop; BADLINE → fix that one line and rerun it.
4. Immediately, ONE db_write (at most 50 ops; new docs, no ifVersion):
   - set runs/RUN/searches/<3-digit seq> = {seq, group, label, filters, matches (the total the result reports, or null), shown, t (TIME), new: [ids printed NEW], repeat: [ids printed KNOWN], dropped: {OLD, DUPKEY, LANGUAGE}, partial: true|false};
   - for each NEW id, set inbox/<source>-<id> = {source, source_id: <id>, title, company, location (full text exactly as shown), workplace, seniority, posted, url (the link exactly as shown), salary (if shown, else ""), found: <today YYYY-MM-DD>, run: RUN, group, first_search: <label>}. No posting text in the inbox.
   - if this search shows something worth noting (0 results where there were many before, far more than expected, the date filter letting old jobs through), add a log entry kind "observation" with numbers.
5. A search is partial when the result shows fewer jobs than the total it reports. Split it only if the search entry says "split": [<filter dimension>, …]: run one call per value of the first dimension, and split again by the next dimension only the parts that are still partial. Never split a keyword search. A part still partial after its last split is recorded as partial.
After the last search of a group: update runs/RUN (ifVersion): append the group to groups_done, searches_done, candidates (running total), partial; and log "group_end" with the group's searches, splits, partial count, new candidates and drops (OLD, DUPKEY, LANGUAGE) and the minutes taken (from the stamps).
If the job board errors twice on the same call, stop searching: list every unrun search in the run's skipped list with the reason, and finish with status "partial".

## 2. Finish
- Update runs/RUN (ifVersion): status "done" (or "partial"), finished (time), minutes (from started and finished), searches_done, candidates, by_group {<group>: new candidates}, summary: "<N> searches · <M> new (<group a> · <group b> …)".
- Log "end" (totals, elapsed minutes, status) and "self_review": what went wrong, what was slow or wasteful, which searches never find anything and could be pruned, what in these instructions was unclear, with concrete suggestions. Be candid; write "no issues" only if that is literally true.
- Do not start stage 2 yourself.
- Final message, one or two lines: "Find: N searches, M new candidates (by group)." plus partial or skipped searches.

## 3. Process log: runs/RUN/log/<3-digit seq>, new docs, numbering continues from 001
Each entry: {seq, t (real time), kind, text (plain, specific, 1–4 sentences), data (optional small object)}. Put it in the same db_write as the work it describes whenever there is one. Kinds: "start", "group_end", "error" (every tool call that fails or returns something unusable: tool, short arguments, error text, what you did next; never retry silently), "deviation" (any time you did not follow these instructions exactly, and why), "unclear" (any case the instructions do not cover, what you decided and why), "observation", "end", "self_review".
