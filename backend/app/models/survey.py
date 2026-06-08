"""SurveyResponse 표 — 게임형 설문 응답.

설계 제약 2:
  - stage1_state: 피부타입·민감도·기왕력 → 진단 '해석 보정'에만 사용(규칙 기반).
  - stage2_4_context: 생활·햇빛·케어 → 진단 점수에 반영하지 않고
    추천 우선순위 '맥락'으로만 사용(P2부터).
"""
import uuid

from sqlalchemy import JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


class SurveyResponse(Base):
    __tablename__ = "survey_responses"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    diagnosis_id: Mapped[str] = mapped_column(String, index=True)

    # Stage 1: 진단 해석 보정 입력 (예: {"피부타입": "건성", "민감도": "높음"})
    stage1_state: Mapped[dict] = mapped_column(JSON, default=dict)
    # Stage 2~4: 추천 맥락 입력 (점수 비반영). (예: {"햇빛노출": "많음"})
    stage2_4_context: Mapped[dict] = mapped_column(JSON, default=dict)
