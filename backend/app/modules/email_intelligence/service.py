import base64
import json
from datetime import datetime, timezone
from email.header import decode_header, make_header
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
from app.modules.email_intelligence.classifier import classify_email, extract_job_hints, parse_received_date
from app.modules.email_intelligence.models import GmailConnection, JobEmail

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


def _extract_plain_text(payload: dict) -> str:
    chunks = []
    mime = payload.get("mimeType", "")
    data = (payload.get("body") or {}).get("data")
    if data and mime == "text/plain":
        try:
            chunks.append(base64.urlsafe_b64decode(data + "==").decode("utf-8", errors="replace"))
        except Exception:
            pass
    for part in payload.get("parts", []) or []:
        chunks.append(_extract_plain_text(part))
    return "\n".join(chunk for chunk in chunks if chunk)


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
        hints = extract_job_hints(subject, body or snippet)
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
        categories[record.category] = categories.get(record.category, 0) + 1

    connection.last_synced_at = datetime.now(timezone.utc)
    db.commit()
    return {"fetched": len(refs), "new_messages": inserted, "updated_messages": updated, "categories": categories}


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
