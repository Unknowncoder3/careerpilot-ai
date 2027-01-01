from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class ApplicationDecision(BaseModel):
    decision: str = Field(pattern="^(approve|reject)$")
    note: str | None = Field(default=None, max_length=1000)


class ApplicationRead(BaseModel):
    id: UUID
    job_id: UUID
    job_title: str
    company: str
    location: str
    source: str
    source_url: str | None
    status: str
    match_score: int
    resume_id: UUID | None
    cover_letter: str
    approval_note: str | None
    created_at: datetime | None
    approved_at: datetime | None
    submitted_at: datetime | None
    submission_supported: bool


class ApplicationListRead(BaseModel):
    total: int
    items: list[ApplicationRead]
