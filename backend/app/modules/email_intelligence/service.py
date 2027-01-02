import base64
import json
from datetime import datetime, timezone
import hashlib
from uuid import UUID
from email.header import decode_header, make_header
from html import unescape
from html.parser import HTMLParser
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from cryptography.fernet import Fernet, InvalidToken
from fastapi import HTTPException
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.modules.candidate.models import CandidateProfile
from app.modules.email_intelligence.classifier import classify_email, extract_job_details, extract_job_hints, extract_job_opportunities, extract_bulk_hiring_drive, parse_received_date
from app.modules.email_intelligence.models import EmailOpportunity, GmailConnection, JobEmail
from app.modules.jobs.service import create_job
from app.modules.applications.service import prepare_application

GMAIL_SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
FRONTEND_URL = "http://localhost:5173"


def _candidate(db: Session) -> CandidateProfile:
    candidate = db.scalar(select(CandidateProfile).order_by(CandidateProfile.created_at))
    if not candidate:
        raise HTTPException(status_code=400, detail="Create your candidate profile first.")
    return candidate


def _oauth_ready() -> bool:
    return bool(settings.google_client_id and settings.google_client_secret and settings.google_redirect_uri)


def _cipher() -> Fernet:
    # Derive a stable Fernet key from the application secret; production must use a strong secret.
    import hashlib
    import base64
    digest = hashlib.sha256(settings.secret_key.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def _encrypt(value: str) -> str:
    return _cipher().encrypt(value.encode("utf-8")).decode("ascii")


def _decrypt(value: str) -> str:
    try:
        return _cipher().decrypt(value.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError) as exc:
        raise HTTPException(status_code=500, detail="Stored Gmail credentials could not be decrypted. Check SECRET_KEY.") from exc


def _flow(state: str | None = None, code_verifier: str | None = None) -> Flow:
    if not _oauth_ready():
        raise HTTPException(status_code=503, detail="Gmail OAuth is not configured. Add GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET to .env.")
    client_config = {
        "web": {
            "client_id": settings.google_client_id,
            "client_secret": settings.google_client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [settings.google_redirect_uri],
        }
    }
    return Flow.from_client_config(
        client_config,
        scopes=GMAIL_SCOPES,
        state=state,
        redirect_uri=settings.google_redirect_uri,
        code_verifier=code_verifier,
        autogenerate_code_verifier=code_verifier is None,
    )


def authorization_url(db: Session) -> str:
    _candidate(db)
    flow = _flow()
    url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )
    if not flow.code_verifier:
        raise HTTPException(status_code=500, detail="Could not initialize Gmail PKCE verification. Try connecting again.")
    signer = URLSafeTimedSerializer(settings.secret_key, salt="careerpilot-gmail-oauth")
    parts = urlsplit(url)
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    # Encrypt the PKCE verifier before placing it in the signed OAuth state.
    # This keeps the verifier confidential while allowing a stateless callback.
    query["state"] = signer.dumps({
        "state": state,
        "code_verifier": _encrypt(flow.code_verifier),
    })
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


def _decode_state(signed_state: str) -> tuple[str, str]:
    signer = URLSafeTimedSerializer(settings.secret_key, salt="careerpilot-gmail-oauth")
    try:
        payload = signer.loads(signed_state, max_age=600)
        state = payload["state"]
        encrypted_verifier = payload["code_verifier"]
        if not isinstance(state, str) or not isinstance(encrypted_verifier, str):
            raise ValueError("Invalid OAuth state payload")
        return state, _decrypt(encrypted_verifier)
    except (BadSignature, SignatureExpired, KeyError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail="Gmail authorization state is invalid or expired. Start the connection again.") from exc


def complete_authorization(db: Session, code: str, signed_state: str) -> str:
    state, code_verifier = _decode_state(signed_state)
    flow = _flow(state, code_verifier)
    try:
        flow.fetch_token(code=code)
        credentials = flow.credentials
        service = build("gmail", "v1", credentials=credentials, cache_discovery=False)
        profile = service.users().getProfile(userId="me").execute()
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Google authorization failed. Check OAuth redirect URI and consent screen configuration.") from exc

    candidate = _candidate(db)
    connection = db.scalar(select(GmailConnection).where(GmailConnection.candidate_id == candidate.id))
    if not connection:
        connection = GmailConnection(candidate_id=candidate.id, email_address=profile["emailAddress"], encrypted_credentials="")
        db.add(connection)
    connection.email_address = profile["emailAddress"]
    connection.encrypted_credentials = _encrypt(credentials.to_json())
    db.commit()
    return profile["emailAddress"]


def gmail_service(db: Session):
    candidate = _candidate(db)
    connection = db.scalar(select(GmailConnection).where(GmailConnection.candidate_id == candidate.id))
    if not connection:
        raise HTTPException(status_code=400, detail="Gmail is not connected.")
    try:
        credentials = Credentials.from_authorized_user_info(json.loads(_decrypt(connection.encrypted_credentials)), scopes=GMAIL_SCOPES)
        if credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
            connection.encrypted_credentials = _encrypt(credentials.to_json())
            db.commit()
        return connection, build("gmail", "v1", credentials=credentials, cache_discovery=False)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Gmail authorization expired or was revoked. Reconnect Gmail.") from exc


def connection_status(db: Session) -> dict:
    candidate = _candidate(db)
    connection = db.scalar(select(GmailConnection).where(GmailConnection.candidate_id == candidate.id))
    return {
        "connected": bool(connection),
        "email_address": connection.email_address if connection else None,
        "connected_at": connection.connected_at if connection else None,
        "last_synced_at": connection.last_synced_at if connection else None,
        "scopes": ["gmail.readonly"],
    }


def disconnect_gmail(db: Session) -> None:
    candidate = _candidate(db)
    connection = db.scalar(select(GmailConnection).where(GmailConnection.candidate_id == candidate.id))
    if connection:
        db.delete(connection)
        db.commit()


def _decode_header(value: str | None) -> str:
    if not value:
        return ""
    try:
        return str(make_header(decode_header(value)))
    except Exception:
        return value


class _EmailHTMLParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.links = []
        self.skip_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "head"}:
            self.skip_depth += 1
        if tag == "a":
            href = dict(attrs).get("href", "")
            if href.startswith(("http://", "https://")):
                self.links.append(href)

    def handle_endtag(self, tag):
        if tag in {"script", "style", "head"} and self.skip_depth:
            self.skip_depth -= 1
        if tag in {"p", "div", "li", "tr", "br", "h1", "h2", "h3"}:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.skip_depth and data.strip():
            self.parts.append(data.strip())


def _decode_part(data: str) -> str:
    try:
        padding = "=" * (-len(data) % 4)
        return base64.urlsafe_b64decode(data + padding).decode("utf-8", errors="replace")
    except Exception:
        return ""


def _extract_plain_text(payload: dict) -> str:
    chunks = []
    mime = payload.get("mimeType", "")
    data = (payload.get("body") or {}).get("data")
    if data:
        decoded = _decode_part(data)
        if mime == "text/plain":
            chunks.append(decoded)
        elif mime == "text/html":
            parser = _EmailHTMLParser()
            try:
                parser.feed(decoded)
                html_text = unescape(" ".join(parser.parts))
                links = "\\nLinks: " + " ".join(parser.links) if parser.links else ""
                chunks.append(html_text + links)
            except Exception:
                pass
    for part in payload.get("parts", []) or []:
        chunks.append(_extract_plain_text(part))
    return "\\n".join(chunk for chunk in chunks if chunk)



def _upsert_email_opportunities(db: Session, candidate_id, email: JobEmail, subject: str, body: str) -> None:
    """Idempotently store one opportunity per distinct job URL in an email."""
    details_list = extract_job_opportunities(subject, body)
    existing = list(db.scalars(
        select(EmailOpportunity).where(EmailOpportunity.job_email_id == email.id)
    ))
    # Remove incomplete machine-generated rows only when this same email
    # already has at least one fully identified opportunity. This preserves
    # broad placement alerts that have no individual job details.
    has_identified_job = any(item.job_title and item.company for item in existing)
    stale_ids = {
        item.id for item in existing
        if has_identified_job and item.review_status == "pending"
        and not item.created_job_id and (not item.job_title or not item.company)
    }
    for item in existing:
        if item.id in stale_ids:
            db.delete(item)
    existing = [item for item in existing if item.id not in stale_ids]
    reusable = next((
        item for item in existing
        if item.review_status == "pending" and not item.created_job_id
        and item.source_key.startswith("legacy:")
    ), None)
    for index, details in enumerate(details_list):
        identity = details.get("apply_url_hint") or (
            (details.get("job_title_hint") or "") + "|" +
            (details.get("company_hint") or "")
        )
        if not identity.strip("|"):
            continue
        if not details.get("job_title_hint") or not details.get("company_hint"):
            continue
        source_key = hashlib.sha256(identity.lower().encode("utf-8")).hexdigest()
        opportunity = next((item for item in existing if item.source_key == source_key), None)
        if opportunity is None and reusable is not None:
            opportunity = reusable
            reusable = None
            opportunity.source_key = source_key
        if opportunity is None:
            opportunity = EmailOpportunity(
                candidate_id=candidate_id,
                job_email_id=email.id,
                source_key=source_key,
            )
            db.add(opportunity)
            existing.append(opportunity)
        if opportunity.review_status == "pending" and not opportunity.created_job_id:
            opportunity.job_title = details["job_title_hint"]
            opportunity.company = details["company_hint"]
            opportunity.location = details["location_hint"]
            opportunity.salary_hint = details["salary_hint"]
            opportunity.deadline_hint = details["deadline_hint"]
            opportunity.apply_url = details["apply_url_hint"]
            opportunity.skills = "|".join(details["skills_hint"])


def sync_messages(db: Session, max_results: int = 50) -> dict:
    connection, service = gmail_service(db)
    candidate = _candidate(db)
    response = service.users().messages().list(
        userId="me", q="newer_than:30d", maxResults=max_results
    ).execute()
    refs = response.get("messages", [])
    categories: dict[str, int] = {}
    inserted = updated = 0

    for reference in refs:
        message = service.users().messages().get(userId="me", id=reference["id"], format="full").execute()
        headers = {item["name"].lower(): item["value"] for item in message.get("payload", {}).get("headers", [])}
        sender = _decode_header(headers.get("from"))
        subject = _decode_header(headers.get("subject"))
        body = _extract_plain_text(message.get("payload", {}))
        snippet = message.get("snippet", "")[:1500]
        classification = classify_email(subject, sender, body or snippet)
        details = extract_job_details(subject, body or snippet)
        received_at = None
        internal_date = message.get("internalDate")
        if internal_date:
            try:
                received_at = datetime.fromtimestamp(int(internal_date) / 1000, tz=timezone.utc)
            except (TypeError, ValueError, OSError):
                received_at = parse_received_date(headers.get("date"))

        record = db.scalar(select(JobEmail).where(
            JobEmail.candidate_id == candidate.id,
            JobEmail.gmail_message_id == message["id"],
        ))
        if not record:
            record = JobEmail(
                candidate_id=candidate.id,
                gmail_message_id=message["id"],
                gmail_thread_id=message.get("threadId", ""),
            )
            db.add(record)
            inserted += 1
        else:
            updated += 1
        record.gmail_thread_id = message.get("threadId", "")
        record.sender = sender[:500]
        record.subject = subject[:1000]
        record.received_at = received_at
        record.snippet = snippet
        record.body_text = ""  # Do not persist full email bodies.
        record.category = classification["category"]
        record.confidence = classification["confidence"]
        record.suggested_action = classification["suggested_action"]
        db.flush()

        if classification["category"] == "job_alert":
            _upsert_email_opportunities(db, candidate.id, record, subject, body or snippet)
        elif classification["category"] == "bulk_hiring_drive":
            # A campaign-level placement drive is not an individual vacancy.
            # Remove only stale, unreviewed empty placeholders from earlier parsing.
            stale_campaign_rows = db.scalars(
                select(EmailOpportunity).where(
                    EmailOpportunity.job_email_id == record.id,
                    EmailOpportunity.review_status == "pending",
                    EmailOpportunity.created_job_id.is_(None),
                    EmailOpportunity.job_title.is_(None),
                    EmailOpportunity.company.is_(None),
                )
            )
            for stale_row in stale_campaign_rows:
                db.delete(stale_row)
        categories[record.category] = categories.get(record.category, 0) + 1

    # Backfill opportunity rows for previously synced job-alert emails.
    # The Gmail query fetches only the newest batch, so older stored alerts
    # may no longer be visited by the normal per-message sync loop.
    stored_job_alerts = db.scalars(
        select(JobEmail).where(
            JobEmail.candidate_id == candidate.id,
            JobEmail.category == "job_alert",
        )
    )
    for stored_email in stored_job_alerts:
        # Re-fetch full MIME content so each individual job link in a digest
        # can become its own opportunity. Existing reviewed rows are preserved.
        try:
            full_message = service.users().messages().get(
                userId="me", id=stored_email.gmail_message_id, format="full"
            ).execute()
            full_body = _extract_plain_text(full_message.get("payload", {}))
        except Exception:
            full_body = ""
        _upsert_email_opportunities(
            db, candidate.id, stored_email, stored_email.subject,
            full_body or stored_email.snippet,
        )

    connection.last_synced_at = datetime.now(timezone.utc)
    db.commit()
    return {"fetched": len(refs), "new_messages": inserted, "updated_messages": updated, "categories": categories}



def get_email_content(db: Session, email_id: UUID) -> dict:
    """Fetch the original content of a stored job-alert email from Gmail on demand."""
    candidate = _candidate(db)
    record = db.scalar(
        select(JobEmail).where(
            JobEmail.id == email_id,
            JobEmail.candidate_id == candidate.id,
        )
    )
    if not record:
        raise HTTPException(status_code=404, detail="Email not found.")
    if record.category != "job_alert":
        raise HTTPException(status_code=422, detail="Full content retrieval is currently limited to job-alert emails.")
    _, service = gmail_service(db)
    try:
        message = service.users().messages().get(
            userId="me", id=record.gmail_message_id, format="full"
        ).execute()
        body = _extract_plain_text(message.get("payload", {}))
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Could not retrieve the original email from Gmail.") from exc
    return {
        "id": record.id,
        "sender": record.sender,
        "subject": record.subject,
        "received_at": record.received_at,
        "body_text": body[:50000],
        "bulk_drive": extract_bulk_hiring_drive(record.subject, body),
    }


def list_emails(db: Session, category: str | None = None, limit: int = 50, offset: int = 0) -> dict:
    candidate = _candidate(db)
    query = select(JobEmail).where(JobEmail.candidate_id == candidate.id)
    if category:
        query = query.where(JobEmail.category == category)
    total_query = select(func.count()).select_from(query.subquery())
    total = db.scalar(total_query) or 0
    rows = list(db.scalars(query.order_by(JobEmail.received_at.desc().nullslast()).offset(offset).limit(limit)))
    return {"total": total, "items": [
        {
            "id": row.id, "sender": row.sender, "subject": row.subject,
            "received_at": row.received_at, "snippet": row.snippet,
            "category": row.category, "confidence": row.confidence,
            "suggested_action": row.suggested_action,
            **extract_job_hints(row.subject, row.snippet),
        } for row in rows
    ]}



def list_opportunities(db: Session, review_status: str | None = None, limit: int = 50, offset: int = 0) -> dict:
    candidate = _candidate(db)
    query = (
        select(EmailOpportunity, JobEmail)
        .join(JobEmail, JobEmail.id == EmailOpportunity.job_email_id)
        .where(EmailOpportunity.candidate_id == candidate.id)
    )
    if review_status:
        query = query.where(EmailOpportunity.review_status == review_status)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.execute(query.order_by(JobEmail.received_at.desc().nullslast()).offset(offset).limit(limit)).all()
    return {
        "total": total,
        "items": [
            {
                "id": opportunity.id,
                "job_email_id": email.id,
                "job_title": opportunity.job_title,
                "company": opportunity.company,
                "location": opportunity.location,
                "salary_hint": opportunity.salary_hint,
                "deadline_hint": opportunity.deadline_hint,
                "apply_url": opportunity.apply_url,
                "skills": [item for item in opportunity.skills.split("|") if item],
                "review_status": opportunity.review_status,
                "created_job_id": opportunity.created_job_id,
                "email_subject": email.subject,
                "email_sender": email.sender,
                "received_at": email.received_at,
            }
            for opportunity, email in rows
        ],
    }


def review_opportunity(db: Session, opportunity_id: UUID, status: str) -> dict:
    candidate = _candidate(db)
    opportunity = db.scalar(
        select(EmailOpportunity).where(
            EmailOpportunity.id == opportunity_id,
            EmailOpportunity.candidate_id == candidate.id,
        )
    )
    if not opportunity:
        raise HTTPException(status_code=404, detail="Email opportunity not found.")
    opportunity.review_status = status
    db.commit()
    return {"id": opportunity.id, "review_status": opportunity.review_status}


def convert_opportunity_to_job(db: Session, opportunity_id: UUID) -> dict:
    candidate = _candidate(db)
    opportunity = db.scalar(
        select(EmailOpportunity).where(
            EmailOpportunity.id == opportunity_id,
            EmailOpportunity.candidate_id == candidate.id,
        )
    )
    if not opportunity:
        raise HTTPException(status_code=404, detail="Email opportunity not found.")
    if opportunity.created_job_id:
        return {"created": False, "job_id": opportunity.created_job_id, "message": "This opportunity has already been added to Job Discovery."}
    if not opportunity.job_title or not opportunity.company:
        raise HTTPException(
            status_code=422,
            detail="CareerPilot could not confidently extract both job title and company. Review the original email and add the opportunity manually in Job Discovery.",
        )
    email = db.get(JobEmail, opportunity.job_email_id)
    payload = {
        "title": opportunity.job_title,
        "company": opportunity.company,
        "location": opportunity.location or "Not specified",
        "description": email.snippet if email else "",
        "required_skills": [item for item in opportunity.skills.split("|") if item],
        "employment_type": None,
        "experience_level": None,
        "salary_min": None,
        "salary_max": None,
        "salary_period": "yearly",
        "currency": "INR",
        "source": "Gmail",
        "source_url": opportunity.apply_url,
        "posted_at": email.received_at if email else None,
    }
    job, created = create_job(db, payload)
    opportunity.created_job_id = job.id
    opportunity.review_status = "approved"
    db.commit()
    application = prepare_application(db, job.id)
    return {"created": created, "job_id": job.id, "application_id": application["id"], "message": "Opportunity added to Job Discovery and an application draft is waiting for your approval."}


def update_opportunity_details(db: Session, opportunity_id: UUID, payload: dict) -> dict:
    candidate = _candidate(db)
    opportunity = db.scalar(
        select(EmailOpportunity).where(
            EmailOpportunity.id == opportunity_id,
            EmailOpportunity.candidate_id == candidate.id,
        )
    )
    if not opportunity:
        raise HTTPException(status_code=404, detail="Email opportunity not found.")
    if opportunity.created_job_id:
        raise HTTPException(status_code=409, detail="This opportunity has already been added to Job Discovery.")
    opportunity.job_title = payload["job_title"].strip()
    opportunity.company = payload["company"].strip()
    opportunity.location = (payload.get("location") or "").strip() or None
    opportunity.salary_hint = (payload.get("salary_hint") or "").strip() or None
    opportunity.deadline_hint = (payload.get("deadline_hint") or "").strip() or None
    opportunity.apply_url = (payload.get("apply_url") or "").strip() or None
    opportunity.skills = "|".join(dict.fromkeys(skill.strip() for skill in payload.get("skills", []) if skill.strip()))
    opportunity.review_status = "reviewed"
    db.commit()
    return {"id": opportunity.id, "message": "Opportunity details saved."}
