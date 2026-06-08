"""Recommendation 표 — ★추천 영역 (진단 기반 생성).

설계 제약 5: 추천 영역은 광고 영역(AdListing)과 '물리적으로 다른 표'다.
  광고는 이 표에 절대 들어오지 않으며, 추천 순위 산정에 개입하지 않는다.

type: '추천'(화이트리스트) / '참고'(근거 제한적)
rank: 개인화 우선순위(작을수록 먼저)
report_5block: AI③ 5블록 설득 리포트 — P3에서 채움(P2에서는 None)
"""
import uuid

from sqlalchemy import JSON, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


class Recommendation(Base):
    __tablename__ = "recommendations"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    diagnosis_id: Mapped[str] = mapped_column(String, index=True)
    ingredient_id: Mapped[int] = mapped_column(ForeignKey("ingredients.id"))

    rank: Mapped[int] = mapped_column(Integer)
    type: Mapped[str] = mapped_column(String)  # '추천' | '참고'

    # 어떤 진단 지표 때문에 선정됐는지(설명용)
    target_indicator: Mapped[str] = mapped_column(String, default="")

    # AI③ 5블록 리포트 (P3에서 생성) — P2에서는 비워둔다
    report_5block: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=None)
