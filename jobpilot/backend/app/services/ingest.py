"""Ingestion pipeline: fetch from all sources -> dedupe/store -> score -> keep."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import Job, Match, Profile
from ..sources import build_sources
from . import matching

settings = get_settings()


def _upsert_job(db: Session, nj) -> Job:
    existing = db.execute(
        select(Job).where(Job.source == nj.source, Job.source_job_id == nj.source_job_id)
    ).scalar_one_or_none()
    if existing:
        return existing
    job = Job(**nj.as_dict())
    db.add(job)
    db.flush()  # get id
    return job


def run_ingest(db: Session, profile: Profile) -> dict:
    sources = build_sources(settings)
    location = profile.locations[0] if profile.locations else None

    fetched = new_jobs = scored = kept = 0
    for src in sources:
        try:
            results = src.search(profile.keywords, location, settings.ingest_results_per_source)
        except Exception:  # noqa: BLE001 - a dead source shouldn't kill the run
            continue
        fetched += len(results)
        for nj in results:
            if not nj.apply_url:
                continue
            before = db.execute(
                select(Job.id).where(Job.source == nj.source, Job.source_job_id == nj.source_job_id)
            ).scalar_one_or_none()
            job = _upsert_job(db, nj)
            if before is None:
                new_jobs += 1

            # Skip if we already have a match for this profile+job.
            already = db.execute(
                select(Match.id).where(Match.profile_id == profile.id, Match.job_id == job.id)
            ).scalar_one_or_none()
            if already:
                continue

            if not matching.prefilter(profile, job):
                continue

            s, rationale = matching.score(profile, job)
            scored += 1
            if s < settings.min_score_to_keep:
                continue

            db.add(Match(profile_id=profile.id, job_id=job.id, score=s,
                         rationale=rationale, status="new"))
            kept += 1

    db.commit()
    return {"fetched": fetched, "new_jobs": new_jobs, "scored": scored, "kept": kept}
