from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.applications.schemas import ApplicationDecision, ApplicationListRead, ApplicationRead
from app.modules.applications.service import decide_application, list_applications, prepare_application

router = APIRouter(prefix="/applications", tags=["Application Agent"])


@router.get("", response_model=ApplicationListRead)
def applications(
    status: str | None = Query(default=None, pattern="^(pending_approval|approved|rejected|submitted|needs_manual_action)$"),
    db: Session = Depends(get_db),
):
    return list_applications(db, status)


@router.post("/prepare/{job_id}", response_model=ApplicationRead)
def prepare(job_id: UUID, db: Session = Depends(get_db)):
    return prepare_application(db, job_id)


@router.patch("/{application_id}/decision", response_model=ApplicationRead)
def decide(application_id: UUID, payload: ApplicationDecision, db: Session = Depends(get_db)):
    return decide_application(db, application_id, payload.decision, payload.note)
