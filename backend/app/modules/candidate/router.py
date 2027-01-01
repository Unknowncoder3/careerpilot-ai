from uuid import UUID
from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.modules.candidate.schemas import CandidateProfileRead, CandidateProfileUpdate, CandidateSkillRead, ResumeAnalysisRead, ResumeRead
from app.modules.candidate.service import analyze_resume, get_or_create_candidate, list_candidate_skills, save_resume, update_candidate

router = APIRouter(prefix="/candidate", tags=["Candidate"])

@router.get("/profile", response_model=CandidateProfileRead)
def read_profile(db: Session = Depends(get_db)):
    return get_or_create_candidate(db)

@router.put("/profile", response_model=CandidateProfileRead)
def write_profile(payload: CandidateProfileUpdate, db: Session = Depends(get_db)):
    return update_candidate(db, payload.model_dump(exclude_unset=True))

@router.post("/resume", response_model=ResumeRead, status_code=201)
async def upload_resume(file: UploadFile = File(...), db: Session = Depends(get_db)):
    return await save_resume(db, file)

@router.post("/resume/{resume_id}/analyze", response_model=ResumeAnalysisRead)
def analyze_uploaded_resume(resume_id: UUID, db: Session = Depends(get_db)):
    return analyze_resume(db, resume_id)

@router.get("/skills", response_model=list[CandidateSkillRead])
def read_skills(db: Session = Depends(get_db)):
    return list_candidate_skills(db)
