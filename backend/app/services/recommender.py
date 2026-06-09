"""AI② 개인화 추천 엔진 (기능 F3).

⚠️ 설계 제약 (반드시 준수)
  - 추천 후보는 화이트리스트(is_whitelisted=true)에서만 고르고 type='추천'. (제약 3)
  - 화이트리스트 밖 관련 성분은 type='참고'(근거 제한적)로 구분, 효능 단정 금지. (제약 3)
  - 광고(AdListing)는 이 엔진에서 일절 조회하지 않는다 → 순위에 개입 불가. (제약 5)
  - 설문 Stage2~4는 진단 점수에 반영하지 않고, '우선순위 맥락'으로만 가볍게 쓴다. (제약 2)

순위(rank) 규칙: 점수 융합이 아니라, 아래 우선순위로 정렬만 한다.
  1) 진단 등급이 심한 지표일수록 먼저
  2) 근거 등급이 높을수록 먼저 (A > B > C)
  3) (맥락) 햇빛 노출이 많으면 색소 관련을 약간 우선
"""
from sqlalchemy.orm import Session

from app.models import Ingredient

# 진단 등급 → '관리 필요 강도'(정렬용 가중치, 점수가 아니라 순서 키)
_SEVERITY_WEIGHT = {
    # 심각도형 지표
    "경도": 1, "중등도": 2, "중증": 3,
    # 수분형 지표
    "보통": 1, "낮음": 2,
}
# '관리 불필요'로 보는 등급(추천 대상에서 제외)
_HEALTHY_GRADES = {"양호", "충분"}

# 근거 등급 → 정렬 가중치
_TIER_WEIGHT = {"A": 3, "B": 2, "C": 1}


def _concern_indicators(scores: dict[str, str]) -> dict[str, int]:
    """관리가 필요한 지표와 그 강도(정렬용)를 추린다."""
    concerns = {}
    for indicator, grade in scores.items():
        if grade in _HEALTHY_GRADES:
            continue
        concerns[indicator] = _SEVERITY_WEIGHT.get(grade, 1)
    return concerns


def generate(
    db: Session,
    diagnosis_id: str,
    scores: dict[str, str],
    stage2_4_context: dict | None = None,
) -> dict:
    """진단 등급 → 추천/참고 목록 생성.

    반환 dict: {
      "concern_indicators": [...],
      "recommended": [item, ...],   # 화이트리스트
      "reference":   [item, ...],   # 근거 제한적
    }
    item = {rank, type, target_indicator, ingredient(ORM), note}
    """
    context = stage2_4_context or {}
    concerns = _concern_indicators(scores)

    # 맥락(Stage2~4): 햇빛 노출이 많으면 '색소' 우선순위를 살짝 올림(점수 아님, 순서 키)
    sun = str(context.get("햇빛노출", "")).strip()
    sun_boost = 1 if sun in {"많음", "높음"} else 0

    # 지표별 '관리 강도'(맥락 반영). 핵심 고민 정렬과 추천 정렬에 함께 쓴다.
    effective_sev = {
        ind: w + (sun_boost if ind == "색소" else 0) for ind, w in concerns.items()
    }
    # 핵심 고민: 강도 높은 순. 추천도 이 순서를 1순위 키로 따라간다.
    concern_order = sorted(concerns.keys(), key=lambda k: -effective_sev[k])
    concern_rank = {ind: i for i, ind in enumerate(concern_order)}

    # 후보 수집: 관심 지표를 targets에 포함하는 모든 성분
    all_ingredients = db.query(Ingredient).all()

    candidates: dict[int, dict] = {}  # ingredient_id → 최적 후보(중복 제거)
    for ing in all_ingredients:
        targets = ing.targets or []
        matched = [ind for ind in concerns if ind in targets]
        if not matched:
            continue
        # 한 성분이 여러 지표에 걸리면, '핵심 고민에 더 가까운' 지표를 대표로
        best_ind = min(matched, key=lambda ind: concern_rank[ind])
        tier_w = _TIER_WEIGHT.get(ing.evidence_tier, 1)
        candidates[ing.id] = {
            "ingredient": ing,
            "target_indicator": best_ind,
            "_rank": concern_rank[best_ind],  # 핵심 고민 순위(작을수록 먼저)
            "_tier": tier_w,
        }

    # 추천(화이트리스트)과 참고로 분리
    recommended_raw = [
        c for c in candidates.values() if c["ingredient"].is_whitelisted
    ]
    reference_raw = [
        c for c in candidates.values() if not c["ingredient"].is_whitelisted
    ]

    def _sort(items: list[dict]) -> list[dict]:
        # 핵심 고민 순서 → 근거 등급 desc → 이름 asc
        return sorted(
            items,
            key=lambda c: (c["_rank"], -c["_tier"], c["ingredient"].name),
        )

    recommended_raw = _sort(recommended_raw)
    reference_raw = _sort(reference_raw)

    # rank 부여(추천 먼저 1..n, 이어서 참고)
    recommended, reference = [], []
    rank = 1
    for c in recommended_raw:
        recommended.append(
            {
                "rank": rank,
                "type": "추천",
                "target_indicator": c["target_indicator"],
                "ingredient": c["ingredient"],
                "note": "",
            }
        )
        rank += 1
    for c in reference_raw:
        reference.append(
            {
                "rank": rank,
                "type": "참고",
                "target_indicator": c["target_indicator"],
                "ingredient": c["ingredient"],
                "note": "근거가 제한적인 성분입니다. 효능을 단정하지 않으며 참고용입니다.",
            }
        )
        rank += 1

    return {
        "concern_indicators": concern_order,  # 위에서 계산한 핵심 고민 순서
        "recommended": recommended,
        "reference": reference,
    }
