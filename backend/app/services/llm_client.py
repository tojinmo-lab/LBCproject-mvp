"""Claude API 호출 창구 (AI③).

- 키가 있으면 실제 Claude(claude-opus-4-8)를 호출한다.
- 키가 없으면 호출하지 않고, 호출부가 '모의(mock)' 응답으로 대체한다
  (오프라인 데모 가능 — 메모리의 '노트북 단독 실행' 원칙).
- 월 호출 한도를 두어 비용을 보호한다.

⚠️ 이 파일은 '글을 쓰는' 호출만 제공한다. 작성과 검토는 서로 다른 system 프롬프트로
   별도 호출하므로(설계 제약), 호출부(report_writer/report_reviewer)에서 분리된다.
"""
from app import config

# 간단한 월 호출 카운터(프로세스 메모리 기준). 데모/MVP용.
_call_count = 0


def available() -> bool:
    return config.llm_available()


def _check_budget() -> None:
    global _call_count
    limit = config.LLM_MONTHLY_CALL_LIMIT
    if limit and _call_count >= limit:
        raise RuntimeError(
            f"LLM 월 호출 한도({limit}회)에 도달했습니다. 비용 보호를 위해 차단합니다."
        )
    _call_count += 1


def complete(system: str, user: str) -> str:
    """system/user 프롬프트로 Claude를 1회 호출하고 텍스트를 돌려준다.

    키가 없으면 RuntimeError. (호출부가 available()로 먼저 확인하고,
    없으면 mock 경로로 빠진다.)
    """
    if not available():
        raise RuntimeError("ANTHROPIC_API_KEY 가 없어 실제 호출을 할 수 없습니다.")

    _check_budget()

    import anthropic

    client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
    message = client.messages.create(
        model=config.LLM_MODEL,
        max_tokens=config.LLM_MAX_TOKENS,
        thinking={"type": "adaptive"},
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    # 텍스트 블록만 모은다(thinking 블록 제외)
    parts = [b.text for b in message.content if getattr(b, "type", None) == "text"]
    return "\n".join(parts).strip()
