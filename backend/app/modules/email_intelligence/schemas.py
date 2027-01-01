from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class GmailStatus(BaseModel):
    connected: bool
    email_address: str | None = None
    connected_at: datetime | None = None
    last_synced_at: datetime | None = None
    scopes: list[str] = ["gmail.readonly"]


class JobEmailRead(BaseModel):
    id: UUID
    sender: str
    subject: str
    received_at: datetime | None
    snippet: str
    category: str
    confidence: int
    suggested_action: str
    job_title_hint: str | None = None
    company_hint: str | None = None
    model_config = ConfigDict(from_attributes=True)


class EmailListRead(BaseModel):
    total: int
    items: list[JobEmailRead]


class GmailSyncRead(BaseModel):
    fetched: int
    new_messages: int
    updated_messages: int
    categories: dict[str, int]


class EmailOpportunityRead(BaseModel):
    id: UUID
    job_email_id: UUID
    job_title: str | None
    company: str | None
    location: str | None
    salary_hint: str | None
    deadline_hint: str | None
    apply_url: str | None
    skills: list[str]
    review_status: str
    created_job_id: UUID | None
    email_subject: str
    email_sender: str
    received_at: datetime | None


class OpportunityReview(BaseModel):
    status: str = Field(pattern="^(pending|reviewed|approved|dismissed)$")


class OpportunityUpdate(BaseModel):
    job_title: str = Field(min_length=2, max_length=240)
    company: str = Field(min_length=2, max_length=200)
    location: str | None = Field(default=None, max_length=240)
    salary_hint: str | None = Field(default=None, max_length=160)
    deadline_hint: str | None = Field(default=None, max_length=120)
    apply_url: str | None = Field(default=None, max_length=1000)
    skills: list[str] = Field(default_factory=list)


class OpportunityListRead(BaseModel):
    total: int
    items: list[EmailOpportunityRead]
