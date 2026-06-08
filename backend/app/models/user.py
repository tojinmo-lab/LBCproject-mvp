"""User 표 — 사용자와 민감정보 동의 여부."""
import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
    # 얼굴·건강정보 등 민감정보 수집 동의 (동의 없으면 진단 불가)
    consent_sensitive: Mapped[bool] = mapped_column(Boolean, default=False)
