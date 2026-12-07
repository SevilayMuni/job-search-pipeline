# Connectors

## How tool references work

The skills name external tools by category, written as `~~category` (for example `~~job board`), instead of a
specific product. Use whatever tool you have connected in that category; the pipeline works the same way.

## Connectors for this plugin

| Category | Placeholder | Used by | Options | Needed? |
| --- | --- | --- | --- | --- |
| Job board search | `~~job board` | find-jobs, score-jobs | Any connector or MCP server that searches job postings and returns posting details: for example the HiringCafe job-search connector (used in the original deployment), or a jobs provider in a web-data connector such as Firecrawl | Optional: without one, add jobs in HQ's Add a job tab or with add-job |
| Browser | `~~browser` | apply | Claude in Chrome, or the Claude desktop app's built-in browser | Optional: without one, apply gives you the link and the checked CV file |
| Job Search HQ | (built in: claude.ai artifacts with a database) | every stage | Created in your account by setup | Required |
| Web page reader | (built in) | add-job, score-jobs | The session's web fetch tool | Used once per page; blocked pages are never worked around |
| Scheduling | (built in) | Find, Score & CVs, watchdog | Your Claude account's scheduled tasks | Optional: without it, run find-jobs and score-jobs by hand |

## Sources the pipeline never automates

LinkedIn pages are never fetched or browsed: LinkedIn's terms prohibit automated access and browser extensions that
scrape it. LinkedIn jobs enter the pipeline only as text the user pastes (HQ's Add a job tab, or add-job). Easy Apply jobs get a
CV like any other job, but the user applies on LinkedIn themselves and marks it applied in HQ (or with
log-application), so the job is skipped if a search finds it again on another board. The same applies to any site
whose terms or robots rules forbid automation.
