# Company-Intelligence Agent

An end-to-end automation pipeline that reads target companies from a Google Sheet, enriches them with Playwright + Google News RSS, persists signals and verdicts in PostgreSQL, evaluates "fit" using Gemini with structured outputs, and syncs the reasoning back to the Sheet on a schedule.

Built for the **LH2 AI Labs · Founder's Office — Automation Intern** assignment using 100% free-tier tools.

## Live Links
- **App (API & Swagger UI):** `https://company-intelligence-agent-i1ad.onrender.com/docs`
- **Results JSON:** `https://company-intelligence-agent-i1ad.onrender.com/results`
- **Google Sheet:** `https://docs.google.com/spreadsheets/d/1eXJ05z9haH_MvvhOza0U9KPomXZ0OWQivVTrxNmU3zk/edit` *(edit access enabled — add a row with Status empty or `Pending`)*

> **Note for reviewers:** If `TRIGGER_API_KEY` is enabled, use the key shared in my submission email to trigger `POST /run` from `/docs`—or wait for the scheduled GitHub Actions run to pick up your new row automatically.

## What "Fit" means
We look for buyers or partners for B2B software and automation.
- **Strong Fit:** sells software, AI, or automation to businesses as a core offering.
- **Moderate Fit:** B2B with a real software/automation angle or need (tech-enabled services, IT consulting).
- **Not a Fit:** mainly consumer, or no evidence of either.

To keep judgments grounded, **confidence is forced to `Low` in code** whenever the company's website cannot be read.

## Architecture
```mermaid
flowchart LR
  GH[GitHub Actions cron] -->|POST /run| API[FastAPI on Render]
  S[(Google Sheet)] -->|pending rows| API
  API --> P[Playwright: home + about]
  API --> N[Google News RSS]
  P --> DB[(Postgres)]
  N --> DB
  P --> G[Gemini judge]
  N --> G
  G --> DB
  G -->|verdict| S