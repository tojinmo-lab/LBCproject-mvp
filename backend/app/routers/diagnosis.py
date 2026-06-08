"""진단 API 엔드포인트 (AI① / 기능 F1).

  POST /diagnosis      : 이미지+설문+환경 → 진단 생성, 등급·Q 반환
  GET  /diagnosis/{id} : 저장된 진단 결과 조회

설계 제약 반영:
  - 결과는 절대 점수가 아니라 '등급 + 신뢰도'.
  - 극저품질(얼굴 미검출·심한 흐림)에만 재촬영 안내, 그 외엔 진행+신뢰도 표시.
"""
import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Diagnosis, EnvFactor, SurveyResponse, User
from app.schemas import DiagnosisResult
from app.services.diagnosis_engine import infer
from app.services.image_quality import assess_quality
from app.services.survey_adjust import adjust

router = APIRouter(tags=["diagnosis"])


def _to_display(scores: dict[str, str]) -> dict[str, str]:
    """등급 뒤에 '(추정)'을 붙여 화면 표시용 문자열을 만든다."""
    return {k: f"{v}(추정)" for k, v in scores.items()}


def _parse_json_field(raw: str, field_name: str) -> dict:
    """폼으로 들어온 JSON 문자열을 dict로 변환한다."""
    if not raw:
        return {}
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=400, detail=f"{field_name}는 올바른 JSON이어야 합니다."
        )
    if not isinstance(value, dict):
        raise HTTPException(
            status_code=400, detail=f"{field_name}는 JSON 객체여야 합니다."
        )
    return value


@router.post("/diagnosis", response_model=DiagnosisResult)
def create_diagnosis(
    image: UploadFile = File(..., description="얼굴 이미지 파일"),
    consent_sensitive: bool = Form(True, description="민감정보 수집 동의"),
    stage1_state: str = Form("{}", description="Stage1 설문(JSON): 타입·민감도 등"),
    stage2_4_context: str = Form("{}", description="Stage2~4 설문(JSON): 생활·햇빛 등"),
    env: str = Form("{}", description="환경 요인(JSON): 지역·자외선 등"),
    db: Session = Depends(get_db),
) -> DiagnosisResult:
    # 1) 민감정보 동의 없으면 진단 불가 (개인정보 보호)
    if not consent_sensitive:
        raise HTTPException(status_code=403, detail="민감정보 수집 동의가 필요합니다.")

    image_bytes = image.file.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="이미지 파일이 비어 있습니다.")

    stage1 = _parse_json_field(stage1_state, "stage1_state")
    stage2_4 = _parse_json_field(stage2_4_context, "stage2_4_context")
    env_data = _parse_json_field(env, "env")

    # 2) 이미지 품질 평가
    quality = assess_quality(image_bytes)
    q = quality["q"]

    # 사용자(동의 기록) 생성
    user = User(consent_sensitive=consent_sensitive)
    db.add(user)
    db.flush()  # user.id 확보

    # 3) 극저품질 → 진단을 진행하지 않고 재촬영만 안내 (저장하지 않음)
    if quality["needs_recapture"]:
        db.commit()
        return DiagnosisResult(
            id="",
            user_id=user.id,
            image_quality_q=q,
            scores={},
            scores_display={},
            confidence={},
            needs_recapture=True,
            message=quality["reason"],
            created_at=datetime.now(timezone.utc),
        )

    # 4) 등급 추론(임시 모델) → Stage1 규칙 기반 해석 보정
    inferred = infer(image_bytes, q)
    adjusted = adjust(inferred["scores"], inferred["confidence"], stage1)
    final_scores = adjusted["scores"]
    confidence = inferred["confidence"]

    # 5) DB 저장 (진단 + 설문 + 환경)
    diagnosis = Diagnosis(
        user_id=user.id,
        image_quality_q=q,
        scores=final_scores,
        confidence=confidence,
        needs_recapture=False,
    )
    db.add(diagnosis)
    db.flush()

    db.add(
        SurveyResponse(
            diagnosis_id=diagnosis.id,
            stage1_state=stage1,
            stage2_4_context=stage2_4,
        )
    )
    db.add(EnvFactor(diagnosis_id=diagnosis.id, data=env_data))
    db.commit()
    db.refresh(diagnosis)

    # 6) 응답 구성
    message = "분석을 완료했습니다."
    if adjusted["notes"]:
        message += " (" + "; ".join(adjusted["notes"]) + ")"

    return DiagnosisResult(
        id=diagnosis.id,
        user_id=diagnosis.user_id,
        image_quality_q=diagnosis.image_quality_q,
        scores=diagnosis.scores,
        scores_display=_to_display(diagnosis.scores),
        confidence=diagnosis.confidence,
        needs_recapture=False,
        message=message,
        created_at=diagnosis.created_at,
    )


@router.get("/diagnosis/{diagnosis_id}", response_model=DiagnosisResult)
def get_diagnosis(diagnosis_id: str, db: Session = Depends(get_db)) -> DiagnosisResult:
    diagnosis = db.get(Diagnosis, diagnosis_id)
    if diagnosis is None:
        raise HTTPException(status_code=404, detail="해당 진단 결과를 찾을 수 없습니다.")

    return DiagnosisResult(
        id=diagnosis.id,
        user_id=diagnosis.user_id,
        image_quality_q=diagnosis.image_quality_q,
        scores=diagnosis.scores,
        scores_display=_to_display(diagnosis.scores),
        confidence=diagnosis.confidence,
        needs_recapture=diagnosis.needs_recapture,
        message="저장된 진단 결과입니다.",
        created_at=diagnosis.created_at,
    )
