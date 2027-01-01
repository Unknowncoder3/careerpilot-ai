import logging

from fastapi import APIRouter, Depends, Query
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.email_intelligence.schemas import EmailListRead, GmailStatus, GmailSyncRead
from app.modules.email_intelligence.service import (
    authorization_url, complete_authorization, connection_status,
    disconnect_gmail, list_emails, sync_messages,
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


@router.get("/emails", response_model=EmailListRead)
def emails(
    category: str | None = Query(default=None, pattern="^(job_alert|application_update|recruiter_message|promotion|other)$"),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    return list_emails(db, category, limit, offset)


@router.delete("/disconnect", status_code=204)
def disconnect(db: Session = Depends(get_db)):
    disconnect_gmail(db)
    return None
