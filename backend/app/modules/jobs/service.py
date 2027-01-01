import hashlib
import re
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.candidate.models import CandidateProfile, CandidateSkill
from app.modules.jobs.models import JobMatch, JobPosting
from app.modules.jobs.scoring import score_job


def get_candidate(db: Session) -> CandidateProfile:
    candidate = db.scalar(select(CandidateProfile).order_by(CandidateProfile.created_at))
    if not candidate:
        raise HTTPException(status_code=400, detail="Create your candidate profile before matching jobs.")
    return candidate


def fingerprint_job(title: str, company: str, location: str, source_url: str | None) -> str:
    identity = source_url.strip().lower() if source_url else "|".join(
        re.sub(r"\s+", " ", part.strip().lower()) for part in (title, company, location)
    )
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()


def serialize_match(job: JobPosting, match: JobMatch) -> dict:
    return {
        "job": job, "score": match.score, "skills_score": match.skills_score,
        "role_score": match.role_score, "location_score": match.location_score,
        "experience_score": match.experience_score, "salary_score": match.salary_score,
        "matched_skills": [x for x in match.matched_skills.split("|") if x],
        "missing_skills": [x for x in match.missing_skills.split("|") if x],
        "recommendation": match.recommendation, "explanation": match.explanation,
    }


def recalculate_match(db: Session, candidate: CandidateProfile, job: JobPosting) -> JobMatch:
    skill_names = list(db.scalars(select(CandidateSkill.name).where(CandidateSkill.candidate_id == candidate.id)))
    result = score_job(candidate, skill_names, job)
    match = db.scalar(select(JobMatch).where(JobMatch.candidate_id == candidate.id, JobMatch.job_id == job.id))
    if not match:
        match = JobMatch(candidate_id=candidate.id, job_id=job.id)
        db.add(match)
    for field, value in result.items():
        if field in {"matched_skills", "missing_skills"}:
            setattr(match, field, "|".join(value))
        else:
            setattr(match, field, value)
    db.flush()
    return match


def create_job(db: Session, payload: dict) -> tuple[JobPosting, bool]:
    candidate = get_candidate(db)
    fingerprint = fingerprint_job(payload["title"], payload["company"], payload["location"], payload.get("source_url"))
    existing = db.scalar(select(JobPosting).where(JobPosting.fingerprint == fingerprint))
    if existing:
        recalculate_match(db, candidate, existing)
        db.commit()
        return existing, False
    data = dict(payload)
    data["required_skills"] = "|".join(data.get("required_skills", []))
    data["fingerprint"] = fingerprint
    job = JobPosting(**data)
    db.add(job)
    try:
        db.flush()
        recalculate_match(db, candidate, job)
        db.commit()
        db.refresh(job)
    except IntegrityError:
        db.rollback()
        existing = db.scalar(select(JobPosting).where(JobPosting.fingerprint == fingerprint))
        if existing:
            return existing, False
        raise
    return job, True


def list_jobs(db: Session, query: str | None = None, location: str | None = None,
              source: str | None = None, min_score: int = 0, recommendation: str | None = None,
              limit: int = 50, offset: int = 0) -> dict:
    candidate = get_candidate(db)
    jobs_query = select(JobPosting)
    if query:
        pattern = f"%{query.strip()}%"
        jobs_query = jobs_query.where((JobPosting.title.ilike(pattern)) | (JobPosting.company.ilike(pattern)) | (JobPosting.description.ilike(pattern)) | (JobPosting.required_skills.ilike(pattern)))
    if location:
        jobs_query = jobs_query.where(JobPosting.location.ilike(f"%{location.strip()}%"))
    if source:
        jobs_query = jobs_query.where(JobPosting.source.ilike(f"%{source.strip()}%"))
    total = db.scalar(select(func.count()).select_from(jobs_query.subquery())) or 0
    jobs = list(db.scalars(jobs_query.order_by(JobPosting.created_at.desc()).offset(offset).limit(limit)))
    results = []
    for job in jobs:
        match = recalculate_match(db, candidate, job)
        if match.score >= min_score and (not recommendation or match.recommendation == recommendation):
            results.append(serialize_match(job, match))
    db.commit()
    results.sort(key=lambda item: item["score"], reverse=True)
    return {"total": total, "items": results}


def get_job_detail(db: Session, job_id: UUID) -> dict:
    candidate = get_candidate(db)
    job = db.get(JobPosting, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    match = recalculate_match(db, candidate, job)
    db.commit()
    return serialize_match(job, match)
