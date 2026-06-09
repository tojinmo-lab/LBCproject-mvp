"""AdListing 표 — ★광고 영역 (입점 업체).

⚠️ 설계 제약 5: 추천(Recommendation)과 '물리적으로 다른 표'다.
   광고는 추천 순위 산정에 절대 들어오지 않으며, 항상 '광고' 라벨을 단다.

⚠️ 설계 제약 6: 병원(미용의료) 광고는 '월정액'만 허용한다.
   매출 연동 정률 과금은 DB에 저장조차 되지 않게 막는다(의료법 제27조).
   → 저장 전 assert_billing_allowed() 로 검증한다.
"""
import uuid

from sqlalchemy import JSON, Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base

# 병원(미용의료) 카테고리에서 허용되는 과금 방식 — 월정액만
HOSPITAL_CATEGORIES = {"병원", "미용의료"}
ALLOWED_HOSPITAL_BILLING = {"월정액"}


class AdBillingError(ValueError):
    """의료법상 금지된 과금 방식 저장 시도."""


def assert_billing_allowed(category: str, billing_type: str) -> None:
    """병원 카테고리는 월정액 외 과금이면 저장을 거부한다(저장 전 호출)."""
    if category in HOSPITAL_CATEGORIES and billing_type not in ALLOWED_HOSPITAL_BILLING:
        raise AdBillingError(
            f"병원 광고는 월정액만 허용됩니다. 거부된 과금 방식: '{billing_type}' "
            "(의료법 제27조 — 매출 연동 정률 과금 금지)"
        )


def _uuid() -> str:
    return str(uuid.uuid4())


class AdListing(Base):
    __tablename__ = "ad_listings"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    partner_name: Mapped[str] = mapped_column(String)
    category: Mapped[str] = mapped_column(String, index=True)
    billing_type: Mapped[str] = mapped_column(String, default="월정액")
    content: Mapped[dict] = mapped_column(JSON, default=dict)  # 광고 카피
    is_ad: Mapped[bool] = mapped_column(Boolean, default=True)  # 항상 '광고'
