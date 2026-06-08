"""표현 규제 필터 (결정적 코드 기반 1차 안전망).

검토 LLM과 별개로, 코드로도 금지 표현을 한 번 더 거른다(이중 안전장치).

설계 제약 4:
  - 의료적 단정·과장 표현은 어떤 성분에도 금지.
  - 효능 단정 표현은 '기능성 심사품(efficacy_allowed=True)'에만 허용.
"""
import re

# 어떤 경우에도 금지(의료적 단정·과장)
_BANNED_ALWAYS = [
    "치료", "완치", "의학적으로 입증", "부작용 없음", "100%",
    "즉시 효과", "질환", "질병을 예방",
]

# 효능 단정 표현(기능성 심사품이 아니면 금지)
_EFFICACY_ASSERTIONS = [
    "개선됩니다", "개선합니다", "효과가 있습니다", "효과적입니다",
    "없애줍니다", "제거합니다", "해결합니다",
]


def scan(text: str, efficacy_allowed: bool) -> list[str]:
    """텍스트에서 위반 표현을 찾아 사유 목록으로 돌려준다(없으면 빈 목록)."""
    issues = []
    for word in _BANNED_ALWAYS:
        if word in text:
            issues.append(f"의료적 단정/과장 표현 '{word}'")
    if not efficacy_allowed:
        for word in _EFFICACY_ASSERTIONS:
            if word in text:
                issues.append(f"기능성 미심사 성분의 효능 단정 표현 '{word}'")
    return issues


def soften(text: str, efficacy_allowed: bool) -> str:
    """위반 표현을 순화한다(최후의 자동 보정)."""
    out = text
    for word in _BANNED_ALWAYS:
        out = out.replace(word, "[표현 검토 필요]")
    if not efficacy_allowed:
        # 단정 → 완곡 표현으로
        out = re.sub(r"개선(됩니다|합니다)", "도움을 줄 수 있는 것으로 알려져 있습니다", out)
        out = out.replace("효과가 있습니다", "관련 정보가 보고되어 있습니다")
        out = out.replace("효과적입니다", "참고할 만합니다")
    return out
