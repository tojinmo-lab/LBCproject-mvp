"""설득 리포트 API (AI③ / 기능 F4).

  POST /reports/generate  : recommendation_id → 5블록 생성·저장 + 납득의 다리

설계 제약: ④근거는 source_refs만 인용 / 작성·검토 LLM 분리 /
효능 표현은 기능성 심사품만 / 출처 환각 금지.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Diagnosis, Ingredient, Recommendation
from app.schemas import FiveBlockReport, ReportGenerateRequest, ReportGenerateResponse
from app.services import report_service
from app.services.recommender import _concern_indicators

router = APIRouter(tags=["report"])


@router.post("/reports/generate", response_model=ReportGenerateResponse)
def generate_report(
    req: ReportGenerateRequest, db: Session = Depends(get_db)
) -> ReportGenerateResponse:
    rec = db.get(Recommendation, req.recommendation_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="해당 추천을 찾을 수 없습니다.")

    ingredient = db.get(Ingredient, rec.ingredient_id)

    # 5블록 생성(또는 캐시)
    report = report_service.generate_for_recommendation(db, rec, force=req.force)

    # 납득의 다리(전환 카피) — 같은 진단의 관리 필요 지표 기준
    diagnosis = db.get(Diagnosis, rec.diagnosis_id)
    concerns = list(_concern_indicators(diagnosis.scores).keys()) if diagnosis else []
    bridge = report_service.generate_bridge(concerns)

    return ReportGenerateResponse(
        recommendation_id=rec.id,
        ingredient_name=ingredient.name,
        target_indicator=rec.target_indicator,
        report=FiveBlockReport(**report),
        bridge_copy=bridge,
    )
