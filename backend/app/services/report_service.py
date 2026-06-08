"""AI③ 설득 리포트 조립기 (F4) — 5블록 + 납득의 다리.

흐름:
  1) 작성 LLM이 ①②③⑤ 생성 (출처 생성 금지)
  2) 검토 LLM이 표현 점검·순화 (작성과 분리)
  3) ④ 근거는 evidence_lookup이 source_refs(화이트리스트 출처)만으로 구성
  4) 5블록 조립 후 Recommendation.report_5block 에 저장(캐싱)

캐싱: 같은 추천에 이미 리포트가 있으면 재호출 없이 재사용(비용 절감·오프라인 대비).
"""
from sqlalchemy.orm import Session

from app.models import Diagnosis, Ingredient, Recommendation
from app.services import (
    evidence_lookup,
    llm_client,
    regulation_filter,
    report_reviewer,
    report_writer,
)


def _assemble(blocks: dict, evidence: dict, efficacy_allowed: bool, review: dict) -> dict:
    return {
        "block1_diagnosis_link": blocks["block1_diagnosis_link"],
        "block2_efficacy": blocks["block2_efficacy"],
        "block3_mechanism": blocks["block3_mechanism"],
        "block4_evidence": evidence,        # ④ 출처만 (LLM 미개입)
        "block5_usage": blocks["block5_usage"],
        "efficacy_allowed": efficacy_allowed,
        "review": {"approved": review["approved"], "issues": review["issues"]},
        "mode": blocks.get("mode", "mock"),
    }


def generate_for_recommendation(
    db: Session, recommendation: Recommendation, force: bool = False
) -> dict:
    """추천 1건에 대한 5블록 리포트를 생성(또는 캐시 반환)한다."""
    # 캐시 사용
    if recommendation.report_5block and not force:
        return recommendation.report_5block

    ingredient = db.get(Ingredient, recommendation.ingredient_id)
    diagnosis = db.get(Diagnosis, recommendation.diagnosis_id)
    indicator = recommendation.target_indicator
    grade = (diagnosis.scores or {}).get(indicator, "해당") if diagnosis else "해당"

    # 효능 표현은 기능성 심사품 + '추천'(화이트리스트)일 때만 허용
    efficacy_allowed = (
        recommendation.type == "추천" and evidence_lookup.is_functional(ingredient)
    )

    # 1) 작성 LLM (①②③⑤)
    blocks = report_writer.write(
        ingredient.name, ingredient.inci, indicator, grade, efficacy_allowed
    )
    # 2) 검토 LLM (분리 호출)
    review = report_reviewer.review(blocks, efficacy_allowed)
    blocks.update(review["revised"])  # 순화된 문안 반영
    # 3) ④ 근거 = source_refs 만
    evidence = evidence_lookup.build_evidence(ingredient)
    # 4) 조립 + 저장(캐싱)
    report = _assemble(blocks, evidence, efficacy_allowed, review)
    recommendation.report_5block = report
    db.add(recommendation)
    db.commit()
    return report


def generate_bridge(concern_indicators: list[str]) -> str:
    """1→2단계 전환 카피('납득의 다리'). 작성 후 표현 규칙으로 순화."""
    focus = ", ".join(concern_indicators[:2]) if concern_indicators else "피부 고민"
    if not llm_client.available():
        text = (
            f"생활 습관만으로는 {focus} 관리에 한계가 있을 수 있어요. "
            f"진단 결과에 맞는 성분을 단계적으로 살펴보면 더 나은 선택을 할 수 있습니다."
        )
        return regulation_filter.soften(text, efficacy_allowed=False)
    try:
        system = (
            "당신은 부드러운 전환 카피라이터다. 2문장 이내, 과장·의료 단정 없이, "
            "사용자가 다음 단계(맞춤 성분 보기)로 자연스럽게 넘어가도록 안내하라."
        )
        text = llm_client.complete(system, f"관리가 필요한 지표: {focus}")
        return regulation_filter.soften(text.strip(), efficacy_allowed=False)
    except Exception:
        text = (
            f"습관 개선만으로는 {focus} 관리에 한계가 있을 수 있어요. "
            "맞춤 성분을 함께 살펴보세요."
        )
        return regulation_filter.soften(text, efficacy_allowed=False)
