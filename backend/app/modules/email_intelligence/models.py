from datetime import datetime
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class GmailConnection(Base):
    __tablename__ = "gmail_connections"

    id: Mapped[object] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    candidate_id: Mapped[object] = mapped_column(UUID(as_uuid=True), ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False, unique=True)
    email_address: Mapped[str] = mapped_column(String(320), nullable=False)
    encrypted_credentials: Mapped[str] = mapped_column(Text, nullable=False)
    connected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class JobEmail(Base):
    __tablename__ = "job_emails"
    __table_args__ = (UniqueConstraint("candidate_id", "gmail_message_id", name="uq_candidate_gmail_message"),)

    id: Mapped[object] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    candidate_id: Mapped[object] = mapped_column(UUID(as_uuid=True), ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False)
    gmail_message_id: Mapped[str] = mapped_column(String(160), nullable=False)
    gmail_thread_id: Mapped[str] = mapped_column(String(160), nullable=False)
    sender: Mapped[str] = mapped_column(String(500), default="")
    subject: Mapped[str] = mapped_column(String(1000), default="")
    received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    snippet: Mapped[str] = mapped_column(Text, default="")
    body_text: Mapped[str] = mapped_column(Text, default="")
    category: Mapped[str] = mapped_column(String(40), default="other", index=True)
    confidence: Mapped[int] = mapped_column(default=0)
    suggested_action: Mapped[str] = mapped_column(String(80), default="review")
    source_label: Mapped[str] = mapped_column(String(80), default="Gmail")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class EmailOpportunity(Base):
    """Structured, reviewable job lead extracted from an email; raw email bodies are never retained."""
    __tablename__ = "email_opportunities"
    __table_args__ = (UniqueConstraint("job_email_id", "source_key", name="uq_email_opportunity_source_key"),)

    id: Mapped[object] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    candidate_id: Mapped[object] = mapped_column(UUID(as_uuid=True), ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    job_email_id: Mapped[object] = mapped_column(UUID(as_uuid=True), ForeignKey("job_emails.id", ondelete="CASCADE"), nullable=False)
    source_key: Mapped[str] = mapped_column(String(64), nullable=False, default="legacy")
    job_title: Mapped[str | None] = mapped_column(String(240), nullable=True)
    company: Mapped[str | None] = mapped_column(String(200), nullable=True)
    location: Mapped[str | None] = mapped_column(String(240), nullable=True)
    salary_hint: Mapped[str | None] = mapped_column(String(160), nullable=True)
    deadline_hint: Mapped[str | None] = mapped_column(String(120), nullable=True)
    apply_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    skills: Mapped[str] = mapped_column(Text, default="")
    review_status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    created_job_id: Mapped[object | None] = mapped_column(UUID(as_uuid=True), ForeignKey("job_postings.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
