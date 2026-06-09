"""피드백 API (AI④ / 기능 F6).

  POST /feedback        : 사용자 액션 1건 기록(조회/클릭/구매/미션완료/만족도/재진단변화)
  GET  /feedback/stats  : (상태→추천)별 채택률·만족도 기초 집계

설계 제약 7: 피드백은 추천·설명 개선에만 사용. 진단 모델 재학습 금지.
08장: FeedbackEvent.recommendation_id 는 Recommendation만 참조(광고 미참조).
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import FeedbackEvent, Recommendation
from app.models.feedback import EVENT_TYPES
from app.schemas import FeedbackOut, FeedbackRequest, FeedbackStats
from app.services import feedback_aggregator

router = APIRouter(tags=["feedback"])


@router.post("/feedback", response_model=FeedbackOut)
def log_feedback(req: FeedbackRequest, db: Session = Depends(get_db)) -> FeedbackOut:
    # 1) 허용된 이벤트 종류만
    if req.event_type not in EVENT_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"허용되지 않은 이벤트 종류입니다: {req.event_type}",
        )
    # 2) recommendation_id가 있으면 '추천'이 실제로 존재해야 함(광고 ID 차단)
    if req.recommendation_id is not None:
        if db.get(Recommendation, req.recommendation_id) is None:
            raise HTTPException(
                status_code=404,
                detail="해당 추천을 찾을 수 없습니다(추천이 아닌 ID는 기록 불가).",
            )

    event = FeedbackEvent(
        user_id=req.user_id,
        recommendation_id=req.recommendation_id,
        event_type=req.event_type,
        value=req.value or {},
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return FeedbackOut.model_validate(event)


@router.get("/feedback/stats", response_model=FeedbackStats)
def feedback_stats(db: Session = Depends(get_db)) -> FeedbackStats:
    result = feedback_aggregator.aggregate(db)
    return FeedbackStats(**result)
