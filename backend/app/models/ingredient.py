"""Ingredient 표 — 성분 마스터 + 근거(화이트리스트).

설계 제약 3:
  - is_whitelisted=true  → 검증 출처 근거가 있는 성분 → '추천' 후보
  - is_whitelisted=false → 근거 제한적 성분        → '참고'로만 표시

evidence_tier(근거 등급): A(식약처 고시 등) > B(CIR·논문) > C(제한적)
targets: 이 성분이 관련된 진단 지표 목록(지표↔성분 매핑). 예: ["색소", "수분"]
source_refs: 인용 가능한 공개 출처 목록(전문 복제 금지, 서지·링크만).
"""
from sqlalchemy import JSON, Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Ingredient(Base):
    __tablename__ = "ingredients"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String, index=True)
    inci: Mapped[str] = mapped_column(String, default="")

    category: Mapped[str] = mapped_column(String, default="화장품")
    # 관련 진단 지표(매핑). 예: ["색소", "수분"]
    targets: Mapped[list] = mapped_column(JSON, default=list)

    # 근거 등급 A/B/C
    evidence_tier: Mapped[str] = mapped_column(String, default="C")
    # true=추천 후보(화이트리스트), false=참고
    is_whitelisted: Mapped[bool] = mapped_column(Boolean, default=False)

    # 인용 가능한 공개 출처 목록
    source_refs: Mapped[list] = mapped_column(JSON, default=list)
    note: Mapped[str] = mapped_column(String, default="")
