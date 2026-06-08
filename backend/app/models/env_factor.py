"""EnvFactor 표 — 환경 요인(지역·날씨·자외선·계절).

진단 점수에 직접 더하지 않고, 추천 맥락(P2 이후)으로 활용한다.
"""
import uuid

from sqlalchemy import JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


class EnvFactor(Base):
    __tablename__ = "env_factors"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    diagnosis_id: Mapped[str] = mapped_column(String, index=True)

    # 예: {"지역": "서울", "자외선지수": "높음", "계절": "여름"}
    data: Mapped[dict] = mapped_column(JSON, default=dict)
