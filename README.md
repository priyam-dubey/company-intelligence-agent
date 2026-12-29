# Company-Intelligence Agent

## What "Fit" means
We look for buyers or partners for B2B software and automation.
- **Strong Fit:** sells software, AI or automation to businesses as a core offering.
- **Moderate Fit:** B2B with a real software/automation angle or need (tech-enabled services, IT consulting).
- **Not a Fit:** mainly consumer, or no evidence of either.

Confidence is forced to Low in code when the website cannot be read.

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
```

## Setup (all free tier)
1. **Sheet:** create one with this header row in `Sheet1`: `Company Name, Website, Status, Fit Call, Confidence, Evidence, Follow-up Question, Reasoning, Last Updated`. `SHEET_ID` is the part of the URL between `/d/` and `/edit`.
2. **Service account:** in console.cloud.google.com create a project (skip any billing trial), enable **Google Sheets API**, go to IAM & Admin > Service Accounts > create > Keys > Add key > JSON. Share the Sheet with the account's `client_email` as Editor. The JSON on one line is `GOOGLE_CREDENTIALS_JSON`.
3. **Supabase:** create a project, click Connect, copy the **Session pooler** string (the direct one is IPv6-only, which Render cannot reach). Add your password and `?sslmode=require`. Tables are created automatically.
4. **Gemini:** create a key at aistudio.google.com. `gemini-2.5-flash` is deprecated, so the default is `gemini-3.5-flash-lite`. Confirm it is in your free tier; change `GEMINI_MODEL` if not.
5. **GitHub:** push to a public repo.
6. **Render:** New > Web Service > connect repo > runtime Docker > Free. Add the variables from `.env.example` and set a long random `TRIGGER_API_KEY`.
7. **GitHub secrets:** Settings > Secrets and variables > Actions: `APP_URL` (Render URL) and `TRIGGER_API_KEY` (same value).
8. **Test:** add a row, run the "Scheduled pipeline run" workflow (or `POST /run` from `/docs`), then open `/results`.

Local: `cp .env.example .env`, then `docker build -t agent .` and `docker run --env-file .env -p 8000:8000 agent`. Docker passes quotes literally, so do not quote values.

## Why these tools
- **FastAPI:** free Swagger UI serves as the test console.
- **Playwright:** reads JavaScript-rendered sites.
- **News RSS:** independent of the company's own marketing, and needs no key.
- **Postgres (Supabase):** unique constraints and upserts make reruns safe.
- **Gemini:** free tier with schema-constrained output.
- **Render + GitHub Actions:** no server to manage; the cron also wakes the sleeping service.

The official Playwright noble image ships **Python 3.12**, not 3.11, so CI uses 3.12 too.

## Behaviour and limits
- A dead site still gets a Low-confidence verdict. A failed judge or database step marks the row `Error`; set it to `Pending` to retry.
- Each run handles `BATCH_LIMIT` rows.
- GitHub cron can be delayed, and is disabled after 60 days of repo inactivity.
- `/results` is public. The private-address check does not cover redirects.
- Render's free instance has 512 MB, so heavy sites may fail to load.

## Next improvements
Automatic retry of errors with an attempt count, verifying each evidence quote against the source text, matching news by domain, and blocking private-network redirects.
