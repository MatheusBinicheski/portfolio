# JobHunter — ATS-tailored resumes + remote job aggregation

A personal-use platform I built to solve a real problem: applying to remote roles from Brazil with one CV ranks badly in ATS systems, and the alternative — manually rewriting a CV per job — doesn't scale past 3 applications a day.

JobHunter automates the boring part of a remote job search **without crossing into spam territory or ToS violations** (no LinkedIn bot, no Upwork form-fillers, no fake submissions).

## What it does

1. **Aggregates jobs** from public, scrape-friendly sources: the RemoteOK JSON API, WeWorkRemotely RSS feeds (4 categories), and HackerNews "Ask HN: Who is hiring?" via the Algolia public API.
2. **Scores each posting** against my profile — positive matches on stack/seniority, negative matches on disqualifying constraints (US citizenship requirements, on-site, junior).
3. **Picks a CV variant** automatically (Senior SWE / Infra+VoIP / Eng Manager) based on which keywords dominate the job description.
4. **Generates a tailored PDF** for each application: bullets are reordered by JD-keyword match per role, skill categories are reshuffled to surface the ones the JD mentions, the summary paragraph is swapped to the matching variant.
5. **Writes an audit sidecar** (`audit.json`) with the JD hash and the chosen bullets, so each application has a reproducible trail.

## Architecture

```
profile/
  master_profile.json         # single source of truth: every bullet, every skill, every cert

resumes/
  templates/
    ats_single_column.html    # ATS-safe Jinja2 template — no columns, no icons, standard fonts
  render_resume.py            # tailoring pipeline (JD → tailored PDF)

platform/
  workers/
    collect_jobs.py           # multi-source aggregator with positive/negative keyword scoring
```

## Stack

- Python 3.12+
- Jinja2 for templating
- Headless Chrome (or Brave) for HTML→PDF
- `urllib` + `xml.etree` for source parsing (zero external HTTP deps in the worker)

## Running it

```bash
# Collect jobs from public sources, rank top 25, write one JD file per job.
python3 platform/workers/collect_jobs.py

# Render a tailored CV for one job.
python3 resumes/render_resume.py \
  --jd apply/jobs/wwr_01_some-cool-startup.txt \
  --slug some_cool_startup_2026-06-04
```

Output lands in `resumes/output/<slug>/` with `resume.pdf`, `resume.html`, and `audit.json`.

## Design choices

- **No LinkedIn automation.** LinkedIn ToS prohibits bots and bans on detection. The signal isn't worth the risk to an existing account.
- **No Upwork form-fillers.** Same reason. Upwork accounts with history are too valuable to gamble.
- **Public sources only.** RemoteOK, WeWorkRemotely and HN all expose machine-readable feeds. No scraping of authenticated pages.
- **ATS-first PDF.** Single-column, no icons, standard sans-serif. The PDF is rendered with headless Chrome to avoid the layout drift you get from `wkhtmltopdf` or LaTeX template hacks.
- **Tailoring is reproducible, not random.** The scoring function is deterministic given a JD; rerunning produces the same CV. The sidecar JSON captures the JD hash and the chosen bullets per role.

## Status

Production for personal use as of June 2026. Used to drive my own US/Canada remote job search.

A future version will add a small FastAPI dashboard for application tracking and a Gmail OAuth integration for auto-classifying recruiter replies, but the core CLI is already useful as-is.
