"""Pydantic request/response models."""
from datetime import datetime
from pydantic import BaseModel, ConfigDict


# ---------- Profile ----------
class ProfileIn(BaseModel):
    full_name: str
    email: str | None = None
    headline: str | None = None
    resume_text: str
    skills: list[str] = []
    locations: list[str] = []
    keywords: list[str] = []
    remote_only: bool = False
    min_salary: int | None = None


class ProfileOut(ProfileIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    updated_at: datetime


# ---------- Job ----------
class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    source: str
    title: str
    company: str | None
    location: str | None
    remote: bool
    salary_min: int | None
    salary_max: int | None
    description: str | None
    apply_url: str
    posted_at: datetime | None


# ---------- Match ----------
class MatchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    score: int
    rationale: str | None
    status: str
    tailored_resume: str | None
    cover_letter: str | None
    applied_at: datetime | None
    job: JobOut


class StatusUpdate(BaseModel):
    status: str  # reviewing | applied | dismissed


class IngestRequest(BaseModel):
    profile_id: int


class IngestResult(BaseModel):
    fetched: int
    new_jobs: int
    scored: int
    kept: int
