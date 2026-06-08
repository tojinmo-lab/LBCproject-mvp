"""Diagnosis 표 — AI① 진단 결과.

설계 제약 1: scores는 절대 점수가 아니라 '등급'을 저장한다.
  예) {"색소": "중등도", "주름": "경도", ...}
  confidence는 지표별 신뢰 수준(높음/보통/낮음)을 저장한다.
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Float, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Diagnosis(Base):
    __tablename__ = "diagnoses"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(String, index=True)

    # 이미지 품질 점수 (0.0~1.0). 진단 정확도가 아니라 '사진이 얼마나 분석하기 좋은지'.
    image_quality_q: Mapped[float] = mapped_column(Float)

    # 등급(절대 점수 아님). 예: {"색소": "중등도", "수분": "낮음"}
    scores: Mapped[dict] = mapped_column(JSON)
    # 지표별 신뢰 수준. 예: {"색소": "보통", "수분": "낮음"}
    confidence: Mapped[dict] = mapped_column(JSON)

    # 극저품질로 재촬영을 권하는 경우 True (그 외에는 항상 진행)
    needs_recapture: Mapped[bool] = mapped_column(default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
