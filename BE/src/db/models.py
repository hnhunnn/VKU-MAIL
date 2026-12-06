import uuid
from datetime import datetime
from typing import Any, Dict

from sqlalchemy import DateTime, Float, ForeignKey, String, Text, UniqueConstraint, func, JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db.base import Base
from src.utils.text_utils import gravatar_url


# GHI CHÚ: Bảng lưu trữ hồ sơ học tập sinh viên VKU (MSSV, lớp, GV hướng dẫn...) phục vụ điền mẫu thư tự động
class StudentProfile(Base):
    __tablename__ = "student_profiles"

    email: Mapped[str] = mapped_column(String(320), primary_key=True)
    student_name: Mapped[str] = mapped_column(String(255), default="")
    student_id: Mapped[str] = mapped_column(String(64), default="")
    home_class: Mapped[str] = mapped_column(String(128), default="")
    class_module: Mapped[str] = mapped_column(String(128), default="")
    course_name: Mapped[str] = mapped_column(String(255), default="")
    phone: Mapped[str] = mapped_column(String(32), default="")
    default_lecturer_email: Mapped[str] = mapped_column(String(320), default="")
    default_lecturer_name: Mapped[str] = mapped_column(String(255), default="")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "student_name": self.student_name or "",
            "student_id": self.student_id or "",
            "home_class": self.home_class or "",
            "class_module": self.class_module or "",
            "course_name": self.course_name or "",
            "phone": self.phone or "",
            "default_lecturer_email": self.default_lecturer_email or "",
            "default_lecturer_name": self.default_lecturer_name or "",
        }


class UserSession(Base):
    __tablename__ = "user_sessions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_token: Mapped[str] = mapped_column(String(96), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(320), index=True)
    auth_method: Mapped[str] = mapped_column(String(32), default="app_password")
    encrypted_app_password: Mapped[str | None] = mapped_column(Text, nullable=True)
    encrypted_google_oauth: Mapped[str | None] = mapped_column(Text, nullable=True)
    encrypted_oauth_code_verifier: Mapped[str | None] = mapped_column(Text, nullable=True)
    synced_deadline_keys: Mapped[dict] = mapped_column(JSON, default=dict)
    last_synced_at: Mapped[str | None] = mapped_column(String(64), nullable=True)
    inbox_cache_key: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    emails: Mapped[list["EmailMetadata"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
    )


class EmailMetadata(Base):
    __tablename__ = "email_metadata"
    __table_args__ = (UniqueConstraint("session_id", "imap_id", name="uq_email_metadata_session_imap"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("user_sessions.id", ondelete="CASCADE"))
    imap_id: Mapped[str] = mapped_column(String(32), index=True)
    subject: Mapped[str] = mapped_column(Text, default="")
    received_at: Mapped[str] = mapped_column(String(128), default="")
    label: Mapped[str] = mapped_column(String(16), default="Info")
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    deadlines: Mapped[list] = mapped_column(JSON, default=list)
    money: Mapped[list] = mapped_column(JSON, default=list)
    gmail_link: Mapped[str] = mapped_column(Text, default="")
    sender_name: Mapped[str] = mapped_column(String(255), default="")
    sender_email: Mapped[str] = mapped_column(String(320), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    session: Mapped[UserSession] = relationship(back_populates="emails")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "imap_id": self.imap_id,
            "subject": self.subject,
            "time": self.received_at,
            "label": self.label,
            "confidence": self.confidence,
            "deadline": list(self.deadlines or []),
            "money": list(self.money or []),
            "gmail_link": self.gmail_link,
            "sender_name": self.sender_name,
            "sender_email": self.sender_email,
            "avatar_url": gravatar_url(self.sender_email),
        }
