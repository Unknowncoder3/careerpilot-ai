from pathlib import Path
from uuid import uuid4
from fastapi import HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.config import settings
from app.modules.candidate.models import CandidateProfile, CandidateSkill, Resume
from app.modules.candidate.resume_parser import extract_resume_text
from app.modules.candidate.skill_extractor import extract_skills

ALLOWED_CONTENT_TYPES = {"application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}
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
        raise HTTPException(status_code=415, detail="Only PDF and DOCX resumes are supported.")
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    content = await upload.read(max_bytes + 1)
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(content) > max_bytes:
        raise HTTPException(status_code=413, detail="Resume exceeds the configured upload limit.")
    candidate = get_or_create_candidate(db)
    stored_name = f"{uuid4()}{extension}"
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    (upload_dir / stored_name).write_bytes(content)
    resume = Resume(candidate_id=candidate.id, original_filename=filename, stored_filename=stored_name,
                    content_type=upload.content_type or "application/octet-stream", size_bytes=len(content))
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return resume

def analyze_resume(db: Session, resume_id):
    resume = db.get(Resume, resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    path = Path(settings.upload_dir) / resume.stored_filename
    try:
        extracted_text = extract_resume_text(path)
    except Exception as exc:
        raise HTTPException(status_code=422, detail="Could not read this resume. Check that the file is a valid PDF or DOCX.") from exc
    if not extracted_text:
        raise HTTPException(status_code=422, detail="No selectable text was found. Scanned PDFs need OCR, which is not included yet.")
    skills = extract_skills(extracted_text)
    resume.extracted_text = extracted_text
    candidate = db.get(CandidateProfile, resume.candidate_id)
    existing = {item.name for item in candidate.skills}
    for skill in skills:
        if skill not in existing:
            db.add(CandidateSkill(candidate_id=candidate.id, name=skill, source="resume"))
    db.commit()
    return {"resume_id": resume.id, "extracted_text_preview": extracted_text[:1200],
            "detected_skills": skills, "text_characters": len(extracted_text)}

def list_candidate_skills(db: Session):
    candidate = get_or_create_candidate(db)
    return list(db.scalars(select(CandidateSkill).where(CandidateSkill.candidate_id == candidate.id).order_by(CandidateSkill.name)))
