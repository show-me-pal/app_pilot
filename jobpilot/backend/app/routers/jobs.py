"""Job ingestion endpoints."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Profile
from ..schemas import IngestRequest, IngestResult
from ..services.ingest import run_ingest

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.post("/ingest", response_model=IngestResult)
def ingest(body: IngestRequest, db: Session = Depends(get_db)):
    """Fetch from all enabled sources, score against the profile, store matches.

    Synchronous for simplicity. For production, move this to a background
    worker (RQ/Celery/arq) and poll for completion.
    """
    profile = db.get(Profile, body.profile_id)
    if not profile:
        raise HTTPException(404, "Profile not found")
    return run_ingest(db, profile)
