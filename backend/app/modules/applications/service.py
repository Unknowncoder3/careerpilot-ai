from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.applications.models import JobApplication
from app.modules.candidate.models import CandidateProfile, CandidateSkill, Resume
from app.modules.jobs.models import JobMatch, JobPosting


def _candidate(db: Session) -> CandidateProfile:
    candidate = db.scalar(select(CandidateProfile).order_by(CandidateProfile.created_at))
    if not candidate:
        raise HTTPException(status_code=400, detail="Create your candidate profile first.")
    return candidate


def _cover_letter(candidate: CandidateProfile, job: JobPosting, skills: list[str]) -> str:
    skill_text = ", ".join(skills[:8]) if skills else "the skills listed in my candidate profile"
    education = candidate.education or "my academic background"
    return (
        f"Dear Hiring Team,\n\n"
        f"I am writing to express my interest in the {job.title} position at {job.company}. "
        f"My background in {education} and experience with {skill_text} align with several "
        f"areas relevant to this opportunity.\n\n"
        f"I would welcome the opportunity to discuss how my skills and project experience "
        f"could contribute to your team. Please find my selected resume attached through "
        f"the application process.\n\n"
        f"Regards,\n{candidate.full_name}"
    )


def prepare_application(db: Session, job_id: UUID) -> dict:
    candidate = _candidate(db)
    job = db.get(JobPosting, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    existing = db.scalar(select(JobApplication).where(
        JobApplication.candidate_id == candidate.id,
        JobApplication.job_id == job.id,
    ))
    if existing:
        return serialize_application(existing, job)
    match = db.scalar(select(JobMatch).where(
        JobMatch.candidate_id == candidate.id,
        JobMatch.job_id == job.id,
    ))
    skills = list(db.scalars(select(CandidateSkill.name).where(CandidateSkill.candidate_id == candidate.id)))
    resume = db.scalar(select(Resume).where(
        Resume.candidate_id == candidate.id,
        Resume.extracted_text.is_not(None),
    ).order_by(Resume.uploaded_at.desc()))
    application = JobApplication(
        candidate_id=candidate.id,
        job_id=job.id,
        resume_id=resume.id if resume else None,
        status="pending_approval",
        match_score=match.score if match else 0,
        cover_letter=_cover_letter(candidate, job, skills),
    )
    db.add(application)
    db.commit()
    db.refresh(application)
    return serialize_application(application, job)


def serialize_application(application: JobApplication, job: JobPosting) -> dict:
    return {
        "id": application.id,
        "job_id": job.id,
        "job_title": job.title,
        "company": job.company,
        "location": job.location,
        "source": job.source,
        "source_url": job.source_url,
        "status": application.status,
        "match_score": application.match_score,
        "resume_id": application.resume_id,
        "cover_letter": application.cover_letter,
        "approval_note": application.approval_note,
        "created_at": application.created_at,
        "approved_at": application.approved_at,
        "submitted_at": application.submitted_at,
        "submission_supported": False,
    }


def list_applications(db: Session, status: str | None = None) -> dict:
    candidate = _candidate(db)
    query = select(JobApplication, JobPosting).join(
        JobPosting, JobPosting.id == JobApplication.job_id
    ).where(JobApplication.candidate_id == candidate.id)
    if status:
        query = query.where(JobApplication.status == status)
    rows = db.execute(query.order_by(JobApplication.created_at.desc())).all()
    return {"total": len(rows), "items": [serialize_application(app, job) for app, job in rows]}


def decide_application(db: Session, application_id: UUID, decision: str, note: str | None = None) -> dict:
    candidate = _candidate(db)
    application = db.scalar(select(JobApplication).where(
        JobApplication.id == application_id,
        JobApplication.candidate_id == candidate.id,
    ))
    if not application:
        raise HTTPException(status_code=404, detail="Application draft not found.")
    if application.status not in {"pending_approval", "approved"}:
        raise HTTPException(status_code=409, detail="This application can no longer be approved or rejected.")
    if decision == "approve":
        application.status = "approved"
        application.approved_at = datetime.now(timezone.utc)
        application.approval_note = note
    elif decision == "reject":
        application.status = "rejected"
        application.approval_note = note
    else:
        raise HTTPException(status_code=422, detail="Decision must be approve or reject.")
    db.commit()
    db.refresh(application)
    job = db.get(JobPosting, application.job_id)
    return serialize_application(application, job)
