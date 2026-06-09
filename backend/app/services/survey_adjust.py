"""설문 Stage 1 기반 진단 '해석 보정'.

⚠️ 설계 제약 2 (반드시 준수)
  - 여러 신호를 가중합해 정밀 점수를 만드는 '융합'을 하지 않는다.
  - 규칙 기반으로 '등급'을 한 단계 조정하는 수준만 한다(범주적 보정).
  - 영상 신뢰도가 '높음'이면 영상 결과를 우선하고 보정하지 않는다
    (영상이 불확실할 때만 자기보고를 참고).
  - Stage 2~4(생활·햇빛·케어)는 점수에 반영하지 않는다(추천 맥락 전용).
"""
import copy

_MOISTURE_ORDER = ["충분", "보통", "낮음"]
_SEVERITY_ORDER = ["양호", "경도", "중등도", "중증"]


def _nudge_down_moisture(grade: str) -> str:
    """수분 등급을 '더 건조한' 쪽으로 한 단계만 이동."""
    try:
        idx = _MOISTURE_ORDER.index(grade)
    except ValueError:
        return grade
    return _MOISTURE_ORDER[min(idx + 1, len(_MOISTURE_ORDER) - 1)]


def _bump_up_severity(grade: str) -> str:
    """심각도 등급을 '더 심한' 쪽으로 한 단계만 이동."""
    try:
        idx = _SEVERITY_ORDER.index(grade)
    except ValueError:
        return grade
    return _SEVERITY_ORDER[min(idx + 1, len(_SEVERITY_ORDER) - 1)]


def adjust(scores: dict, confidence: dict, stage1_state: dict | None) -> dict:
    """Stage1 자기보고로 진단 등급 해석을 규칙 기반 보정한다.

    반환: {"scores": 보정된 등급, "notes": [보정 사유 문자열...]}
    """
    if not stage1_state:
        return {"scores": scores, "notes": []}

    adjusted = copy.deepcopy(scores)
    notes: list[str] = []

    skin_type = stage1_state.get("피부타입")
    sensitivity = stage1_state.get("민감도")
    history = stage1_state.get("기왕력", "")

    # 규칙 1) 건성 보고 + 수분 신뢰도 '높음' 아님 → 수분 한 단계 더 건조하게
    if skin_type == "건성" and confidence.get("수분") != "높음":
        before = adjusted.get("수분")
        after = _nudge_down_moisture(before)
        if before != after:
            adjusted["수분"] = after
            notes.append(f"자기보고(건성)를 반영해 수분 해석을 '{before}'→'{after}'로 조정")

    # 규칙 2) 기왕력에 '색소' 경험 + 색소 신뢰도 '높음' 아님 → 색소 한 단계 상향
    #         (영상이 불확실할 때만 자기보고를 우선 참고)
    if "색소" in (history or "") and confidence.get("색소") != "높음":
        before = adjusted.get("색소")
        after = _bump_up_severity(before)
        if before != after:
            adjusted["색소"] = after
            notes.append(f"자기보고(색소 기왕력)를 반영해 색소 해석을 '{before}'→'{after}'로 조정")

    # 규칙 3) 민감도 '높음' → 점수는 바꾸지 않고 '단정 회피' 메모만 남긴다
    #         (여러 신호를 합산하지 않음 — 추정 폭을 두는 수준)
    if sensitivity == "높음":
        notes.append("민감도 높음: 자극 가능성을 고려해 단정 대신 추정 폭을 둠")

    # 규칙 4) 사용자가 고른 '주요 고민' 지표 → 해당 지표를 한 단계 상향
    #         (영상 신뢰도가 '높음'이 아닐 때만. 자기보고로 고민을 우선 반영)
    main = stage1_state.get("주요고민")
    if main in adjusted and confidence.get(main) != "높음":
        before = adjusted[main]
        after = _nudge_down_moisture(before) if main == "수분" else _bump_up_severity(before)
        if before != after:
            adjusted[main] = after
            notes.append(f"자기보고(주요 고민: {main})를 반영해 '{before}'→'{after}'로 조정")

    return {"scores": adjusted, "notes": notes}
