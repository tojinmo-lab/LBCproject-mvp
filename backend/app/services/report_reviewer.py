"""검토 LLM — 작성된 글의 표현을 점검 (AI③ / F4).

⚠️ 설계 제약 4: 작성 LLM과 '분리된' 호출이다(다른 system 프롬프트, 별도 호출).
  효능 과장·의료적 단정을 1차 필터링한다.
키가 없으면 결정적 규칙(regulation_filter)으로 검토를 대체한다(오프라인 데모).
"""
import json

from app.services import llm_client, regulation_filter

_BLOCK_KEYS = ("block1_diagnosis_link", "block2_efficacy", "block3_mechanism", "block5_usage")

_SYSTEM = """당신은 화장품 광고 표현 규제 검토자다. 반드시 JSON만 출력한다.
의료적 단정(치료/완치/부작용 없음 등)과 과장(100%/즉시 효과)을 찾아 순화하라.
efficacy_allowed=false 이면 효능 단정 표현도 완곡하게 고쳐라.
출력 키: approved(bool), issues(string 배열), revised(원래 4개 블록 키를 가진 객체)."""


def _mock_review(blocks: dict, efficacy_allowed: bool) -> dict:
    """규칙 기반 검토: 위반 표현을 찾고 자동 순화한다."""
    issues, revised = [], {}
    for key in _BLOCK_KEYS:
        text = blocks.get(key, "")
        found = regulation_filter.scan(text, efficacy_allowed)
        if found:
            issues.extend([f"[{key}] {i}" for i in found])
            text = regulation_filter.soften(text, efficacy_allowed)
        revised[key] = text
    return {"approved": len(issues) == 0, "issues": issues, "revised": revised}


def review(blocks: dict, efficacy_allowed: bool) -> dict:
    """4개 블록을 검토해 {approved, issues, revised, mode} 반환."""
    if not llm_client.available():
        return {**_mock_review(blocks, efficacy_allowed), "mode": "mock"}
    try:
        payload = {k: blocks.get(k, "") for k in _BLOCK_KEYS}
        user = (
            f"efficacy_allowed: {str(efficacy_allowed).lower()}\n"
            f"검토 대상(JSON):\n{json.dumps(payload, ensure_ascii=False)}"
        )
        text = llm_client.complete(_SYSTEM, user)
        t = text.strip()
        if t.startswith("```"):
            t = t.split("```")[1]
            if t.startswith("json"):
                t = t[4:]
        result = json.loads(t[t.find("{") : t.rfind("}") + 1])
        result.setdefault("revised", payload)
        result.setdefault("issues", [])
        result.setdefault("approved", len(result["issues"]) == 0)
        # 안전망: LLM 검토 후에도 코드 규칙으로 한 번 더 순화
        for key in _BLOCK_KEYS:
            txt = str(result["revised"].get(key, payload[key]))
            if regulation_filter.scan(txt, efficacy_allowed):
                txt = regulation_filter.soften(txt, efficacy_allowed)
            result["revised"][key] = txt
        return {**result, "mode": "real"}
    except Exception:
        return {**_mock_review(blocks, efficacy_allowed), "mode": "mock"}
