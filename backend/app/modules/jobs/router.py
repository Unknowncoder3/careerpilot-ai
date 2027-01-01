from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.jobs.schemas import JobCreate, JobListRead, JobMatchRead
from app.modules.jobs.service import create_job, get_job_detail, list_jobs

router = APIRouter(prefix="/jobs", tags=["Job Intelligence"])


@router.post("", response_model=JobMatchRead, status_code=201)
def add_job(payload: JobCreate, db: Session = Depends(get_db)):
    job, created = create_job(db, payload.model_dump())
    result = get_job_detail(db, job.id)
    result["created"] = created
    return result


@router.get("", response_model=JobListRead)
def discover_jobs(
    q: str | None = Query(default=None, max_length=160),
    location: str | None = Query(default=None, max_length=160),
    source: str | None = Query(default=None, max_length=80),
    min_score: int = Query(default=0, ge=0, le=100),
    recommendation: str | None = Query(default=None, pattern="^(apply|review|low_match)$"),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    return list_jobs(db, q, location, source, min_score, recommendation, limit, offset)


@router.get("/{job_id}", response_model=JobMatchRead)
def job_detail(job_id: UUID, db: Session = Depends(get_db)):
    return get_job_detail(db, job_id)
