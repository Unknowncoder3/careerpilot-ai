import logging

from fastapi import APIRouter, Depends, Query
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.email_intelligence.schemas import EmailListRead, GmailStatus, GmailSyncRead, OpportunityListRead, OpportunityReview, OpportunityUpdate
from app.modules.email_intelligence.service import (
    authorization_url, complete_authorization, connection_status,
    disconnect_gmail, get_email_content, list_emails, list_opportunities, review_opportunity, convert_opportunity_to_job, sync_messages, update_opportunity_details,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/integrations/gmail", tags=["Gmail Intelligence"])


@router.get("/status", response_model=GmailStatus)
def status(db: Session = Depends(get_db)):
    return connection_status(db)


@router.get("/connect")
def connect(db: Session = Depends(get_db)):
    return RedirectResponse(authorization_url(db), status_code=302)


@router.get("/callback")
def callback(code: str | None = None, state: str | None = None, error: str | None = None, db: Session = Depends(get_db)):
    if error:
        return RedirectResponse("http://localhost:5173/?gmail=denied")
    if not code or not state:
        return RedirectResponse("http://localhost:5173/?gmail=failed")
    try:
        complete_authorization(db, code, state)
        return RedirectResponse("http://localhost:5173/?gmail=connected")
    except Exception:
        # Never log OAuth codes or tokens; record only the exception traceback.
        logger.exception("Gmail OAuth callback failed")
        return RedirectResponse("http://localhost:5173/?gmail=failed")


@router.post("/sync", response_model=GmailSyncRead)
def sync(db: Session = Depends(get_db)):
    return sync_messages(db)


@router.get("/emails/{email_id}/content")
def email_content(email_id: str, db: Session = Depends(get_db)):
    from uuid import UUID
    from fastapi import HTTPException
    try:
        parsed_id = UUID(email_id)
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid email ID.")
    return get_email_content(db, parsed_id)


@router.get("/emails", response_model=EmailListRead)
def emails(
    category: str | None = Query(default=None, pattern="^(job_alert|bulk_hiring_drive|application_update|recruiter_message|interview|assessment|offer|rejection|promotion|other)$"),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    return list_emails(db, category, limit, offset)


@router.delete("/disconnect", status_code=204)
def disconnect(db: Session = Depends(get_db)):
    disconnect_gmail(db)
    return None


@router.get("/opportunities", response_model=OpportunityListRead)
def opportunities(
    review_status: str | None = Query(default=None, pattern="^(pending|approved|dismissed)$"),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    return list_opportunities(db, review_status, limit, offset)


@router.patch("/opportunities/{opportunity_id}/review")
def update_opportunity_review(
    opportunity_id: str,
    payload: OpportunityReview,
    db: Session = Depends(get_db),
):
    from uuid import UUID
    try:
        parsed_id = UUID(opportunity_id)
    except ValueError:
        from fastapi import HTTPException
        raise HTTPException(status_code=422, detail="Invalid opportunity ID.")
    return review_opportunity(db, parsed_id, payload.status)


@router.post("/opportunities/{opportunity_id}/convert")
def convert_opportunity(
    opportunity_id: str,
    db: Session = Depends(get_db),
):
    from uuid import UUID
    try:
        parsed_id = UUID(opportunity_id)
    except ValueError:
        from fastapi import HTTPException
        raise HTTPException(status_code=422, detail="Invalid opportunity ID.")
    return convert_opportunity_to_job(db, parsed_id)


@router.patch("/opportunities/{opportunity_id}")
def update_opportunity(
    opportunity_id: str,
    payload: OpportunityUpdate,
    db: Session = Depends(get_db),
):
    from uuid import UUID
    from fastapi import HTTPException
    try:
        parsed_id = UUID(opportunity_id)
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid opportunity ID.")
    return update_opportunity_details(db, parsed_id, payload.model_dump())
