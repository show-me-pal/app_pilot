"""Generate a tailored resume and a cover letter for a specific job.

Important: this reorders/reframes what is ALREADY in the master resume to
match the posting. The prompt explicitly forbids inventing experience, so the
output stays truthful.
"""
from __future__ import annotations

from ..models import Job, Profile
from . import llm

RESUME_SYSTEM = (
    "You are an expert resume editor. Rewrite the candidate's master resume so it "
    "targets the given job. Reorder and re-emphasize real content; mirror the "
    "posting's language where the candidate genuinely has the experience. "
    "NEVER invent skills, employers, dates, or achievements not present in the "
    "master resume. Output clean plain text, ready to paste."
)

COVER_SYSTEM = (
    "You write concise, specific cover letters (250-350 words). Ground every claim "
    "in the candidate's real resume. No clichés, no invented facts, no filler. "
    "Address the company and role directly."
)


def _job_block(job: Job) -> str:
    return (
        f"Title: {job.title}\n"
        f"Company: {job.company or '-'}\n"
        f"Location: {job.location or '-'}\n"
        f"Description:\n{(job.description or '')[:6000]}"
    )


def tailor_resume(profile: Profile, job: Job) -> str:
    user = (
        f"MASTER RESUME:\n{profile.resume_text}\n\n"
        f"TARGET JOB:\n{_job_block(job)}\n\n"
        "Produce the tailored resume now."
    )
    return llm.complete(RESUME_SYSTEM, user, max_tokens=2000)


def write_cover_letter(profile: Profile, job: Job) -> str:
    user = (
        f"CANDIDATE NAME: {profile.full_name}\n"
        f"RESUME:\n{profile.resume_text[:6000]}\n\n"
        f"TARGET JOB:\n{_job_block(job)}\n\n"
        "Write the cover letter now."
    )
    return llm.complete(COVER_SYSTEM, user, max_tokens=900)
