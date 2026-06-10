"""Score how well a job fits a profile.

Two-stage:
1. Cheap deterministic pre-filter (salary, remote, obvious keyword overlap)
   to avoid spending tokens on hopeless matches.
2. LLM scoring for everything that survives, returning 0-100 + a rationale.
"""
from __future__ import annotations

from ..models import Job, Profile
from . import llm

SYSTEM = (
    "You are a precise technical recruiter. Given a candidate profile and a job "
    "posting, judge fit on skills, seniority, and domain. Be skeptical: reward "
    "real overlap, penalize missing must-haves. Score 0-100."
)


def _keyword_overlap(profile: Profile, job: Job) -> float:
    text = f"{job.title} {job.description or ''}".lower()
    if not profile.skills:
        return 1.0
    hits = sum(1 for s in profile.skills if s.lower() in text)
    return hits / len(profile.skills)


def prefilter(profile: Profile, job: Job) -> bool:
    """Return True if the job is worth scoring with the LLM."""
    if profile.remote_only and not job.remote:
        # allow if location text hints remote
        if not (job.location and "remote" in job.location.lower()):
            return False
    if profile.min_salary and job.salary_max and job.salary_max < profile.min_salary:
        return False
    # require at least a sliver of keyword overlap
    return _keyword_overlap(profile, job) > 0 or not profile.skills


def score(profile: Profile, job: Job) -> tuple[int, str]:
    """Return (score 0-100, rationale)."""
    user = f"""CANDIDATE
Headline: {profile.headline or '-'}
Skills: {', '.join(profile.skills) or '-'}
Resume:
{profile.resume_text[:6000]}

JOB
Title: {job.title}
Company: {job.company or '-'}
Location: {job.location or '-'}
Description:
{(job.description or '')[:6000]}

Respond as JSON: {{"score": <int 0-100>, "rationale": "<2 sentences: strengths and gaps>"}}"""
    try:
        data = llm.complete_json(SYSTEM, user, max_tokens=400)
        s = max(0, min(100, int(data.get("score", 0))))
        return s, str(data.get("rationale", "")).strip()
    except Exception as e:  # noqa: BLE001 - never let one bad job kill ingest
        # Fall back to keyword heuristic so the pipeline keeps moving.
        heuristic = int(_keyword_overlap(profile, job) * 100)
        return heuristic, f"(heuristic score; LLM scoring failed: {e})"
