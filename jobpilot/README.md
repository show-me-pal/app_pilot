# JobPilot

A candidate-side job-application assistant. It pulls postings from job-board
APIs that **permit programmatic access**, scores each one against your resume
with an LLM, and drafts a tailored resume + cover letter per posting — then puts
everything in a review queue where **you** approve and submit.

This is the human-in-the-loop design on purpose. See [Why no auto-submit](#why-no-auto-submit).

---

## Stack

| Layer     | Tech                                   |
|-----------|----------------------------------------|
| Backend   | FastAPI + SQLAlchemy 2.0 (Python 3.12) |
| Database  | PostgreSQL 16                          |
| AI        | Anthropic Messages API                 |
| Frontend  | React 18 + Vite                        |
| Deploy    | Docker Compose                         |

Job sources (all ToS-friendly, free keys): **Adzuna**, **USAJobs**, **The Muse**.

---

## Quick start (Docker)

```bash
cp .env.example .env      # then fill in your keys (see below)
docker compose up --build
```

- Frontend → http://localhost:5173
- API docs → http://localhost:8000/docs
- Health  → http://localhost:8000/api/health  (shows which sources are live)

### Run without Docker

```bash
# backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL=postgresql+psycopg://jobpilot:jobpilot@localhost:5432/jobpilot
uvicorn app.main:app --reload

# frontend (new terminal)
cd frontend
npm install && npm run dev
```

---

## Getting the API keys

| Key | Where | Notes |
|-----|-------|-------|
| `ANTHROPIC_API_KEY` | console.anthropic.com | Powers scoring + tailoring |
| `ADZUNA_APP_ID` / `ADZUNA_APP_KEY` | developer.adzuna.com | Free, instant. Your workhorse source |
| `USAJOBS_API_KEY` / `USAJOBS_EMAIL` | developer.usajobs.gov/apirequest | Free; the email becomes the User-Agent (required) |
| `THEMUSE_API_KEY` | themuse.com/developers/api/v2 | Optional — works keyless at a lower rate limit |

The app degrades gracefully: any source without keys is simply skipped, and
`/api/health` tells you which are active.

---

## How it works

```
                 ┌─────────────┐
   Run search →  │  ingest.py  │ ── fetch ──► Adzuna / USAJobs / The Muse
                 └──────┬──────┘
                        │ dedupe + store (jobs table)
                        ▼
                 ┌─────────────┐
                 │ matching.py │  prefilter (salary/remote/keywords)
                 │             │  → LLM score 0-100 + rationale
                 └──────┬──────┘
                        │ keep matches ≥ MIN_SCORE_TO_KEEP
                        ▼
                 Review queue (frontend)
                        │  you click "Tailor docs"
                        ▼
                 ┌──────────────┐
                 │ tailoring.py │  resume rewrite + cover letter
                 └──────┬───────┘
                        │  you review/edit, click "Open posting ↗"
                        ▼
                 You submit on the employer's site → "Mark applied"
```

### Key endpoints

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/api/profiles` | Create your profile (resume, skills, keywords) |
| POST | `/api/jobs/ingest` | Fetch + score against a profile |
| GET  | `/api/matches?profile_id=1&status=new` | The review queue |
| POST | `/api/matches/{id}/tailor` | Generate tailored resume + cover letter |
| PATCH| `/api/matches/{id}/status` | Mark applied / dismissed |

The raw schema lives in `backend/schema.sql` if you'd rather drive the DB from
SQL than let SQLAlchemy create tables.

---

## Why no auto-submit

The "auto-apply" piece of tools like this is the part that gets accounts banned
and applications auto-rejected:

- **Board ToS.** LinkedIn/Indeed prohibit automated scraping and submission, ban
  accounts, and have won litigation over it. This project deliberately uses only
  APIs that *permit* access, and it never logs into a board on your behalf.
- **Effectiveness.** Mass auto-tailored applications are increasingly detectable
  on the employer side and dilute your signal. Twenty thoughtful applications
  beat five hundred sprayed ones.

So JobPilot automates the genuinely valuable 80% — discovery, scoring, and
drafting — and keeps you on the final click. If you later want to push docs into
a specific ATS that offers an official applicant API (e.g. Greenhouse/Lever
where a company exposes one), that's a clean place to extend `services/` without
touching a board's ToS.

---

## Extending it

- **More sources:** add a class in `backend/app/sources/` implementing
  `JobSource.search()` returning `NormalizedJob`s, then register it in
  `sources/__init__.py`. Nothing else changes.
- **Background ingest:** `/api/jobs/ingest` is synchronous for clarity. For
  scale, move `run_ingest` into a worker (arq/RQ/Celery) and poll.
- **Embeddings prefilter:** swap the keyword `prefilter` for a vector search
  (pgvector) to cut LLM scoring costs before the expensive call.

---

## Production notes

- Replace `Base.metadata.create_all` (dev convenience in `main.py`) with Alembic
  migrations against `schema.sql`.
- Put the API behind auth before exposing it — there's no user auth in this
  scaffold (it assumes single-user/local).
- Rotate keys via your host's secret manager; never commit `.env`.
