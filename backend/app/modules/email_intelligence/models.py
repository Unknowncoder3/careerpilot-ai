from datetime import datetime
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint, func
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
