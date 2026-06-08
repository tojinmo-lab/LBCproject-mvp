"""근거(④ 블록) 빌더.

⚠️ 설계 제약 4 (핵심): ④ 근거 블록은 LLM이 생성하지 않는다.
   오직 화이트리스트 성분의 source_refs(검증 출처)만 인용한다.
   → LLM이 출처·논문을 지어내는 것을 원천 차단한다.
"""
from app.models import Ingredient


def build_evidence(ingredient: Ingredient) -> dict:
    """성분의 저장된 출처만으로 근거 블록을 만든다."""
    citations = list(ingredient.source_refs or [])
    if citations:
        note = f"근거 등급 {ingredient.evidence_tier} · 아래 공개 출처에 기반합니다."
    else:
        note = "등록된 공개 출처가 없어 근거를 표시할 수 없습니다."
    return {
        "citations": citations,       # 화이트리스트 출처만 (LLM 미개입)
        "evidence_tier": ingredient.evidence_tier,
        "note": note,
    }


def validate_citations(ingredient: Ingredient, citations: list[str]) -> list[str]:
    """근거 인용이 모두 화이트리스트 출처(source_refs) 안에 있는지 검증한다.

    화이트리스트 밖(=지어낸/외부) 출처가 있으면 그 목록을 돌려준다(있으면 위반).
    설계 제약 4를 코드로 강제하는 안전망.
    """
    allowed = set(ingredient.source_refs or [])
    return [c for c in citations if c not in allowed]


def is_functional(ingredient: Ingredient) -> bool:
    """기능성 심사(식약처 기능성 고시)를 받은 성분인지.

    효능 표현은 이 값이 True일 때만 허용한다(설계 제약 4).
    """
    return any("기능성" in (ref or "") for ref in (ingredient.source_refs or []))
