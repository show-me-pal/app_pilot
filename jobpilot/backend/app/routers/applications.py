"""The review queue: list matches, generate docs, update status.

Human-in-the-loop by design: this app never submits an application. The
candidate reviews each match, generates/edits docs, then clicks through to
apply_url to submit themselves and marks it applied.
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from ..database import get_db
from ..models import Match
from ..schemas import MatchOut, StatusUpdate
from ..services import tailoring

router = APIRouter(prefix="/api/matches", tags=["matches"])

VALID_STATUSES = {"new", "reviewing", "tailored", "applied", "dismissed"}


@router.get("", response_model=list[MatchOut])
def list_matches(
    profile_id: int,
    status: str | None = Query(None),
    min_score: int = Query(0),
    db: Session = Depends(get_db),
):
    stmt = (
        select(Match)
        .options(joinedload(Match.job))
        .where(Match.profile_id == profile_id, Match.score >= min_score)
        .order_by(Match.score.desc())
    )
    if status:
        stmt = stmt.where(Match.status == status)
    return db.execute(stmt).scalars().all()


@router.post("/{match_id}/tailor", response_model=MatchOut)
def tailor(match_id: int, db: Session = Depends(get_db)):
    match = db.execute(
        select(Match).options(joinedload(Match.job), joinedload(Match.profile)).where(Match.id == match_id)
    ).scalar_one_or_none()
    if not match:
        raise HTTPException(404, "Match not found")

    match.tailored_resume = tailoring.tailor_resume(match.profile, match.job)
    match.cover_letter = tailoring.write_cover_letter(match.profile, match.job)
    if match.status == "new":
        match.status = "tailored"
    db.commit()
    db.refresh(match)
    return match


@router.patch("/{match_id}/status", response_model=MatchOut)
def update_status(match_id: int, body: StatusUpdate, db: Session = Depends(get_db)):
    if body.status not in VALID_STATUSES:
        raise HTTPException(400, f"Invalid status. Allowed: {sorted(VALID_STATUSES)}")
    match = db.execute(
        select(Match).options(joinedload(Match.job)).where(Match.id == match_id)
    ).scalar_one_or_none()
    if not match:
        raise HTTPException(404, "Match not found")
    match.status = body.status
    if body.status == "applied":
        match.applied_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(match)
    return match
