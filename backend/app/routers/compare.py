"""재진단 변화추적 API (기능 F8 / S-008).

  GET /diagnosis/compare?current=<id>&previous=<id>

⚠️ 설계 제약: 정밀 비교는 '개념 시연' 수준.
   촬영 조건(이미지 품질)이 너무 다르면 비교를 생략하고 현재 상태만 안내한다.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Diagnosis
from app.schemas import CompareResponse

router = APIRouter(tags=["diagnosis"])

# 등급 순서(앞쪽이 더 좋음)
_SEVERITY = ["양호", "경도", "중등도", "중증"]
_MOISTURE = ["충분", "보통", "낮음"]
_Q_GAP_LIMIT = 0.3  # 품질 차가 이보다 크면 '조건 불일치'로 비교 생략


def _rank(grade: str) -> int:
    if grade in _SEVERITY:
        return _SEVERITY.index(grade)
    if grade in _MOISTURE:
        return _MOISTURE.index(grade)
    return -1


def _direction(before: str, after: str) -> str:
    rb, ra = _rank(before), _rank(after)
    if rb < 0 or ra < 0:
        return "유지"
    if ra < rb:
        return "개선"   # 등급이 더 좋아짐
    if ra > rb:
        return "악화"
    return "유지"


@router.get("/diagnosis/compare", response_model=CompareResponse)
def compare(current: str, previous: str, db: Session = Depends(get_db)) -> CompareResponse:
    cur = db.get(Diagnosis, current)
    prev = db.get(Diagnosis, previous)
    if cur is None or prev is None:
        raise HTTPException(status_code=404, detail="비교할 진단 결과를 찾을 수 없습니다.")

    # 촬영 조건(품질) 차이가 크면 비교 생략
    if abs(cur.image_quality_q - prev.image_quality_q) > _Q_GAP_LIMIT:
        return CompareResponse(
            comparable=False,
            message="촬영 조건이 달라 변화 비교를 생략합니다. 현재 상태만 확인하세요.",
        )

    changes = {}
    for ind, after in (cur.scores or {}).items():
        before = (prev.scores or {}).get(ind)
        if before is None:
            continue
        changes[ind] = {
            "before": before,
            "after": after,
            "direction": _direction(before, after),
        }
    return CompareResponse(
        comparable=True,
        message="동일 조건 촬영 기준 변화입니다.",
        changes=changes,
    )
