"""작성 LLM — 5블록 중 ①②③⑤ 생성 (AI③ / F4).

⚠️ 설계 제약 4:
  - LLM은 ①진단연결 ②효능 ③원리+모식도 ⑤사용맥락만 쓴다.
  - ④근거는 절대 쓰지 않는다(출처 생성 금지 → evidence_lookup이 담당).
  - 효능 표현은 efficacy_allowed=True(기능성 심사품)일 때만.
키가 없으면 결정적 '모의(mock)' 문안으로 대체한다(오프라인 데모).
"""
import json

from app.services import llm_client

_SYSTEM = """당신은 화장품 성분 설명을 쓰는 작성자다. 반드시 JSON만 출력한다.
규칙:
- 키는 정확히 block1_diagnosis_link, block2_efficacy, block3_mechanism, block5_usage 네 개.
- 출처·논문·연구를 절대 지어내지 마라(근거 블록은 다른 곳에서 처리한다).
- "치료/완치/부작용 없음/100%" 같은 의료적 단정·과장 표현 금지.
- efficacy_allowed=false 이면 효능을 단정하지 말고 완곡하게("도움을 줄 수 있는 것으로 알려져 있습니다") 표현.
- 각 블록은 2~3문장, 쉬운 한국어."""


def _user_prompt(name, inci, target_indicator, grade, efficacy_allowed) -> str:
    return (
        f"성분명: {name} (INCI: {inci})\n"
        f"관련 진단 지표: {target_indicator} (등급: {grade})\n"
        f"efficacy_allowed: {str(efficacy_allowed).lower()}\n\n"
        "위 정보로 4개 블록을 JSON으로 작성하라.\n"
        "- block1_diagnosis_link: 진단 결과와 이 성분을 연결(왜 당신에게 추천되는지)\n"
        "- block2_efficacy: 기대할 수 있는 점(효능 규칙 준수)\n"
        "- block3_mechanism: 작동 원리를 모식도처럼 단계로 풀어 설명\n"
        "- block5_usage: 사용 맥락·주의(언제·어떻게 쓰면 좋은지)"
    )


def _extract_json(text: str) -> dict:
    """코드펜스를 제거하고 JSON을 파싱한다."""
    t = text.strip()
    if t.startswith("```"):
        t = t.split("```")[1]
        if t.startswith("json"):
            t = t[4:]
    start, end = t.find("{"), t.rfind("}")
    return json.loads(t[start : end + 1])


def _mock(name, target_indicator, grade, efficacy_allowed) -> dict:
    eff = (
        f"{name}은(는) {target_indicator} 관리에 도움을 줄 수 있는 성분으로 알려져 있습니다."
        if not efficacy_allowed
        else f"{name}은(는) {target_indicator} 개선에 도움을 주는 성분입니다."
    )
    return {
        "block1_diagnosis_link": (
            f"진단에서 {target_indicator}이(가) '{grade}'로 나타나, "
            f"{target_indicator}에 관여하는 {name}을(를) 우선 살펴볼 만합니다."
        ),
        "block2_efficacy": eff,
        "block3_mechanism": (
            f"① 피부 표면에 도포 → ② {name} 성분이 작용 부위에 닿음 → "
            f"③ {target_indicator} 관련 과정에 단계적으로 관여하는 원리입니다."
        ),
        "block5_usage": (
            "세안 후 기초 단계에서 꾸준히 사용하고, 자극이 느껴지면 빈도를 낮추세요. "
            "자외선 차단과 함께 사용하면 더 좋습니다."
        ),
    }


def write(name, inci, target_indicator, grade, efficacy_allowed) -> dict:
    """4개 블록(①②③⑤)을 생성해 dict로 돌려준다. mode 포함."""
    if not llm_client.available():
        return {**_mock(name, target_indicator, grade, efficacy_allowed), "mode": "mock"}
    try:
        text = llm_client.complete(
            _SYSTEM, _user_prompt(name, inci, target_indicator, grade, efficacy_allowed)
        )
        blocks = _extract_json(text)
        # 필수 키 확인
        for k in ("block1_diagnosis_link", "block2_efficacy", "block3_mechanism", "block5_usage"):
            blocks[k] = str(blocks.get(k, "")).strip()
        return {**blocks, "mode": "real"}
    except Exception:
        return {**_mock(name, target_indicator, grade, efficacy_allowed), "mode": "mock"}
