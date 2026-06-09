"""광고(AdListing) API — ★추천과 완전히 분리된 엔드포인트 (P4).

  GET /listings?category=...  : 카테고리별 광고 목록

설계 제약 5: 이 API는 Recommendation 을 일절 조회하지 않는다.
  광고는 추천 순위에 개입할 수 없고, 항상 '광고' 라벨을 단다.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AdListing
from app.schemas import AdListingOut, AdListingResponse

router = APIRouter(tags=["listing"])


@router.get("/listings", response_model=AdListingResponse)
def get_listings(category: str, db: Session = Depends(get_db)) -> AdListingResponse:
    rows = (
        db.query(AdListing)
        .filter(AdListing.category == category, AdListing.is_ad.is_(True))
        .all()
    )
    return AdListingResponse(
        category=category,
        label="광고",
        listings=[AdListingOut.model_validate(r) for r in rows],
    )
