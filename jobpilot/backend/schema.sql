-- JobPilot schema (PostgreSQL)
-- This mirrors the SQLAlchemy models in app/models.py. SQLAlchemy will
-- create the tables on startup, but this file is here so you can read,
-- migrate, or hand-tune the schema directly in SQL if you prefer.

CREATE TABLE IF NOT EXISTS profiles (
    id              SERIAL PRIMARY KEY,
    full_name       TEXT        NOT NULL,
    email           TEXT,
    headline        TEXT,                       -- e.g. "Senior Data Engineer"
    resume_text     TEXT        NOT NULL,        -- master resume, plain text
    skills          TEXT[]      NOT NULL DEFAULT '{}',
    locations       TEXT[]      NOT NULL DEFAULT '{}',  -- preferred locations
    keywords        TEXT[]      NOT NULL DEFAULT '{}',  -- search terms for sources
    remote_only     BOOLEAN     NOT NULL DEFAULT FALSE,
    min_salary      INTEGER,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS jobs (
    id              SERIAL PRIMARY KEY,
    source          TEXT        NOT NULL,        -- 'adzuna' | 'usajobs' | 'themuse'
    source_job_id   TEXT        NOT NULL,        -- id from the source
    title           TEXT        NOT NULL,
    company         TEXT,
    location        TEXT,
    remote          BOOLEAN     NOT NULL DEFAULT FALSE,
    salary_min      INTEGER,
    salary_max      INTEGER,
    description     TEXT,
    apply_url       TEXT        NOT NULL,        -- where the human submits
    posted_at       TIMESTAMPTZ,
    fetched_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (source, source_job_id)
);

CREATE INDEX IF NOT EXISTS idx_jobs_fetched_at ON jobs (fetched_at DESC);

-- A match links a profile to a job, with the AI score and any generated docs.
CREATE TABLE IF NOT EXISTS matches (
    id              SERIAL PRIMARY KEY,
    profile_id      INTEGER     NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    job_id          INTEGER     NOT NULL REFERENCES jobs(id)     ON DELETE CASCADE,
    score           INTEGER     NOT NULL,        -- 0..100
    rationale       TEXT,                         -- why it matched / gaps
    status          TEXT        NOT NULL DEFAULT 'new',
                    -- new | reviewing | tailored | applied | dismissed
    tailored_resume TEXT,
    cover_letter    TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    applied_at      TIMESTAMPTZ,
    UNIQUE (profile_id, job_id)
);

CREATE INDEX IF NOT EXISTS idx_matches_status ON matches (status);
CREATE INDEX IF NOT EXISTS idx_matches_score  ON matches (score DESC);
