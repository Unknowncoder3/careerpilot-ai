from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict, EmailStr, Field

class CandidateProfileRead(BaseModel):
    id: UUID
    full_name: str
    headline: str | None
    email: EmailStr | None
    phone: str | None
    education: str | None
    experience_level: str
    preferred_locations: str
    preferred_roles: str
    minimum_monthly_salary: int | None
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)

class CandidateProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=160)
    headline: str | None = Field(default=None, max_length=240)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=40)
    education: str | None = Field(default=None, max_length=240)
    experience_level: str | None = Field(default=None, max_length=40)
    preferred_locations: str | None = None
    preferred_roles: str | None = None
    minimum_monthly_salary: int | None = Field(default=None, ge=0)

class ResumeRead(BaseModel):
    id: UUID
    original_filename: str
    content_type: str
    size_bytes: int
    uploaded_at: datetime
    model_config = ConfigDict(from_attributes=True)

class ResumeAnalysisRead(BaseModel):
    resume_id: UUID
    extracted_text_preview: str
    detected_skills: list[str]
    text_characters: int

class CandidateSkillRead(BaseModel):
    id: UUID
    name: str
    source: str
    model_config = ConfigDict(from_attributes=True)
