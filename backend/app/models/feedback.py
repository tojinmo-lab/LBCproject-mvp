"""FeedbackEvent 표 — AI④ (추천·설명 개선용 로그).

⚠️ 설계 제약 7 (반드시 준수)
  - 피드백은 추천·설명(F3·F4) 개선에만 사용한다.
  - 진단 모델(F1)은 절대 재학습하지 않는다(이 표는 진단 학습에 쓰이지 않음).

⚠️ 08장 데이터 모델
  - recommendation_id 는 ★Recommendation만 가리킨다(AdListing 참조 필드 없음).
    → 광고는 피드백 집계에 섞이지 않는다(구조적 분리).
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base

# 허용 이벤트 종류 (PRD 08장)
EVENT_TYPES = {"조회", "클릭", "구매", "미션완료", "만족도", "재진단변화"}


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class FeedbackEvent(Base):
    __tablename__ = "feedback_events"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    user_id: Mapped[str | None] = mapped_column(String, nullable=True)
    # ★추천만 참조(광고 미참조). 미션완료·재진단변화 등은 null 허용.
    recommendation_id: Mapped[str | None] = mapped_column(
        ForeignKey("recommendations.id"), nullable=True
    )
    event_type: Mapped[str] = mapped_column(String, index=True)
    value: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
