from pathlib import Path
from uuid import UUID

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.modules.candidate.models import CandidateProfile, Resume

ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}
ALLOWED_EXTENSIONS = {".pdf", ".docx"}


def get_or_create_candidate(db: Session) -> CandidateProfile:
    candidate = db.scalar(select(CandidateProfile).order_by(CandidateProfile.created_at))
    if candidate:
        return candidate

    candidate = CandidateProfile(full_name="Your Name")
    db.add(candidate)
    db.commit()
    db.refresh(candidate)
    return candidate


def update_candidate(db: Session, payload: dict) -> CandidateProfile:
    candidate = get_or_create_candidate(db)
    for field, value in payload.items():
        setattr(candidate, field, value)
    db.commit()
    db.refresh(candidate)
    return candidate


async def save_resume(db: Session, upload: UploadFile) -> Resume:
    filename = Path(upload.filename or "resume").name
    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS or upload.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only PDF and DOCX resumes are supported.",
        )

    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    content = await upload.read(max_bytes + 1)
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(content) > max_bytes:
        raise HTTPException(status_code=413, detail="Resume exceeds the configured upload limit.")

    candidate = get_or_create_candidate(db)
    stored_name = f"{UUID(int=__import__('uuid').uuid4().int)}{extension}"
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    destination = upload_dir / stored_name

    # Store opaque filenames, never trust the user-supplied path.
    destination.write_bytes(content)

    resume = Resume(
        candidate_id=candidate.id,
        original_filename=filename,
        stored_filename=stored_name,
        content_type=upload.content_type or "application/octet-stream",
        size_bytes=len(content),
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return resume
