"""AI④ 기초 적중도 집계 (F6).

⚠️ 설계 제약 7: 이 집계는 추천·설명 개선용 지표일 뿐,
   진단 모델(F1) 재학습에 사용하지 않는다.

(상태→추천)별 채택률·만족도를 계산한다.
  - 상태 = 추천 선정 지표(target_indicator)
  - 추천 = 성분(ingredient)
  - 채택률 = (클릭 + 구매) / 조회
  - 만족도 = 👍 / (👍 + 👎)
"""
from sqlalchemy.orm import Session

from app.models import FeedbackEvent, Ingredient, Recommendation


def aggregate(db: Session) -> dict:
    events = db.query(FeedbackEvent).all()

    # recommendation_id → {indicator, ingredient, counts...}
    buckets: dict[str, dict] = {}

    def bucket_for(rec_id: str) -> dict | None:
        if rec_id in buckets:
            return buckets[rec_id]
        rec = db.get(Recommendation, rec_id)
        if rec is None:
            return None
        ing = db.get(Ingredient, rec.ingredient_id)
        b = {
            "indicator": rec.target_indicator,
            "ingredient": ing.name if ing else "(알수없음)",
            "views": 0, "clicks": 0, "purchases": 0,
            "satisfaction_up": 0, "satisfaction_total": 0,
        }
        buckets[rec_id] = b
        return b

    for ev in events:
        if not ev.recommendation_id:
            continue  # 미션완료·재진단변화 등은 (상태→추천) 집계 대상 아님
        b = bucket_for(ev.recommendation_id)
        if b is None:
            continue
        if ev.event_type == "조회":
            b["views"] += 1
        elif ev.event_type == "클릭":
            b["clicks"] += 1
        elif ev.event_type == "구매":
            b["purchases"] += 1
        elif ev.event_type == "만족도":
            b["satisfaction_total"] += 1
            if str((ev.value or {}).get("rating", "")).lower() in {"up", "👍", "good", "1"}:
                b["satisfaction_up"] += 1

    rows = []
    for b in buckets.values():
        views = b["views"]
        sat_total = b["satisfaction_total"]
        rows.append({
            **b,
            "adoption_rate": round((b["clicks"] + b["purchases"]) / views, 3) if views else 0.0,
            "satisfaction_rate": round(b["satisfaction_up"] / sat_total, 3) if sat_total else 0.0,
        })
    # 채택률 높은 순 정렬
    rows.sort(key=lambda r: (-r["adoption_rate"], -r["views"]))

    return {"total_events": len(events), "by_recommendation": rows}
