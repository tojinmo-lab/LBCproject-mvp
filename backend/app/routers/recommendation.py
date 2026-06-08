"""추천 API 엔드포인트 (AI② / 기능 F3).

  POST /recommendations              : diagnosis_id → 추천/참고 목록 생성·저장
  GET  /recommendations/{diagnosis_id}: 저장된 추천 목록 조회

설계 제약: 추천(화이트리스트)/참고(근거 제한적) 구분, 광고 미개입.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Diagnosis, Ingredient, Recommendation, SurveyResponse
from app.schemas import (
    IngredientOut,
    RecommendationItem,
    RecommendationListOut,
    RecommendationRequest,
)
from app.services import recommender

router = APIRouter(tags=["recommendation"])


def _to_item(rec_id, rank, type_, target_indicator, ingredient, note) -> RecommendationItem:
    return RecommendationItem(
        id=rec_id,
        rank=rank,
        type=type_,
        target_indicator=target_indicator,
        ingredient=IngredientOut.model_validate(ingredient),
        note=note,
    )


@router.post("/recommendations", response_model=RecommendationListOut)
def create_recommendations(
    req: RecommendationRequest, db: Session = Depends(get_db)
) -> RecommendationListOut:
    # 1) 진단 확인
    diagnosis = db.get(Diagnosis, req.diagnosis_id)
    if diagnosis is None:
        raise HTTPException(status_code=404, detail="해당 진단 결과를 찾을 수 없습니다.")

    # 2) 추천 '맥락'으로 쓸 Stage2~4 설문(있으면). 점수에는 반영하지 않음.
    survey = (
        db.query(SurveyResponse)
        .filter(SurveyResponse.diagnosis_id == diagnosis.id)
        .first()
    )
    stage2_4 = survey.stage2_4_context if survey else {}

    # 3) 추천 엔진 실행 (화이트리스트만 추천, 그 외 참고)
    result = recommender.generate(
        db, diagnosis.id, diagnosis.scores, stage2_4
    )

    # 4) 기존 추천 삭제 후 재생성(같은 진단 재요청 시 중복 방지)
    db.query(Recommendation).filter(
        Recommendation.diagnosis_id == diagnosis.id
    ).delete()

    recommended_items, reference_items = [], []
    for group, out_list in (
        (result["recommended"], recommended_items),
        (result["reference"], reference_items),
    ):
        for c in group:
            rec = Recommendation(
                diagnosis_id=diagnosis.id,
                ingredient_id=c["ingredient"].id,
                rank=c["rank"],
                type=c["type"],
                target_indicator=c["target_indicator"],
                report_5block=None,  # P3에서 채움
            )
            db.add(rec)
            db.flush()  # rec.id 확보
            out_list.append(
                _to_item(
                    rec.id, c["rank"], c["type"], c["target_indicator"],
                    c["ingredient"], c["note"],
                )
            )
    db.commit()

    if recommended_items:
        message = "진단 결과에 맞는 추천 성분을 정리했습니다."
    else:
        message = "관리가 필요한 지표가 뚜렷하지 않아 추천 성분이 없습니다."

    return RecommendationListOut(
        diagnosis_id=diagnosis.id,
        concern_indicators=result["concern_indicators"],
        recommended=recommended_items,
        reference=reference_items,
        message=message,
    )


@router.get("/recommendations/{diagnosis_id}", response_model=RecommendationListOut)
def get_recommendations(
    diagnosis_id: str, db: Session = Depends(get_db)
) -> RecommendationListOut:
    rows = (
        db.query(Recommendation)
        .filter(Recommendation.diagnosis_id == diagnosis_id)
        .order_by(Recommendation.rank)
        .all()
    )
    if not rows:
        raise HTTPException(
            status_code=404, detail="저장된 추천 목록이 없습니다. 먼저 추천을 생성하세요."
        )

    recommended_items, reference_items = [], []
    for r in rows:
        ing = db.get(Ingredient, r.ingredient_id)
        note = "" if r.type == "추천" else "근거가 제한적인 성분입니다. 참고용입니다."
        item = _to_item(r.id, r.rank, r.type, r.target_indicator, ing, note)
        (recommended_items if r.type == "추천" else reference_items).append(item)

    return RecommendationListOut(
        diagnosis_id=diagnosis_id,
        concern_indicators=[],
        recommended=recommended_items,
        reference=reference_items,
        message="저장된 추천 목록입니다.",
    )
