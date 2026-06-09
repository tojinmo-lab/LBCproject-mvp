"""P5 피드백(F6) + 재진단 비교(F8) 검증 테스트.

설계 제약 7: 피드백은 추천·설명 개선에만 / 진단 모델 재학습 금지.
08장: FeedbackEvent.recommendation_id 는 Recommendation만 참조(광고 미참조).
"""
from app.models import Diagnosis
from tests.conftest import make_good_image


def _make_recs(client):
    diag = client.post(
        "/diagnosis",
        files={"image": ("f.jpg", make_good_image(), "image/jpeg")},
        data={"consent_sensitive": "true"},
    ).json()
    rec = client.post("/recommendations", json={"diagnosis_id": diag["id"]}).json()
    return diag, rec


# ── 피드백 로깅 ──────────────────────────────────────────────────
def test_log_six_event_types(seeded_client):
    """조회/클릭/구매/미션완료/만족도/재진단변화 6종을 기록할 수 있다."""
    _, rec = _make_recs(seeded_client)
    rec_id = rec["recommended"][0]["id"]
    for ev in ["조회", "클릭", "구매", "만족도"]:
        r = seeded_client.post("/feedback", json={"event_type": ev, "recommendation_id": rec_id})
        assert r.status_code == 200
    # 추천과 무관한 이벤트(미션완료·재진단변화)는 recommendation_id 없이도 기록
    for ev in ["미션완료", "재진단변화"]:
        r = seeded_client.post("/feedback", json={"event_type": ev})
        assert r.status_code == 200


def test_invalid_event_type_rejected(seeded_client):
    """허용되지 않은 이벤트 종류는 거부된다."""
    r = seeded_client.post("/feedback", json={"event_type": "광고클릭"})
    assert r.status_code == 400


def test_feedback_cannot_reference_ad(client_with_ads):
    """[제약] 광고(AdListing) ID로는 피드백을 기록할 수 없다(추천만 참조)."""
    ad_id = client_with_ads.get("/listings", params={"category": "운동·웰니스"}).json()["listings"][0]["id"]
    r = client_with_ads.post("/feedback", json={"event_type": "클릭", "recommendation_id": ad_id})
    assert r.status_code == 404  # 추천이 아니므로 거부


def test_feedback_model_has_no_ad_reference():
    """[구조적 분리] FeedbackEvent 표에 광고(adlisting) 참조 컬럼이 없다."""
    from app.models import FeedbackEvent

    cols = set(FeedbackEvent.__table__.columns.keys())
    assert "recommendation_id" in cols
    assert not any("ad" in c.lower() for c in cols)


# ── 기초 집계 ────────────────────────────────────────────────────
def test_stats_adoption_and_satisfaction(seeded_client):
    """(상태→추천)별 채택률·만족도가 집계된다."""
    _, rec = _make_recs(seeded_client)
    item = rec["recommended"][0]
    rec_id = item["id"]
    name = item["ingredient"]["name"]

    # 조회 2, 클릭 1 → 채택률 0.5 / 만족도 👍 1건 → 1.0
    seeded_client.post("/feedback", json={"event_type": "조회", "recommendation_id": rec_id})
    seeded_client.post("/feedback", json={"event_type": "조회", "recommendation_id": rec_id})
    seeded_client.post("/feedback", json={"event_type": "클릭", "recommendation_id": rec_id})
    seeded_client.post("/feedback", json={"event_type": "만족도", "recommendation_id": rec_id, "value": {"rating": "up"}})

    stats = seeded_client.get("/feedback/stats").json()
    row = next(r for r in stats["by_recommendation"] if r["ingredient"] == name)
    assert row["views"] == 2
    assert row["clicks"] == 1
    assert row["adoption_rate"] == 0.5
    assert row["satisfaction_rate"] == 1.0
    # 진단 재학습 미사용 안내가 포함된다
    assert "재학습" in stats["note"]


# ── 재진단 변화추적 ──────────────────────────────────────────────
def test_compare_same_condition_shows_change(seeded_session):
    """동일 조건(품질 유사) 두 진단은 지표 변화를 보여준다."""
    prev = Diagnosis(user_id="u", image_quality_q=0.9,
                     scores={"색소": "중등도", "수분": "낮음"}, confidence={})
    cur = Diagnosis(user_id="u", image_quality_q=0.88,
                    scores={"색소": "경도", "수분": "보통"}, confidence={})
    seeded_session.add_all([prev, cur])
    seeded_session.commit()

    from app.routers.compare import compare
    res = compare(current=cur.id, previous=prev.id, db=seeded_session)
    assert res.comparable is True
    assert res.changes["색소"]["direction"] == "개선"  # 중등도→경도
    assert res.changes["수분"]["direction"] == "개선"  # 낮음→보통


def test_compare_skips_when_quality_differs(seeded_session):
    """촬영 조건(품질) 차이가 크면 비교를 생략한다."""
    prev = Diagnosis(user_id="u", image_quality_q=0.9, scores={"색소": "중등도"}, confidence={})
    cur = Diagnosis(user_id="u", image_quality_q=0.4, scores={"색소": "경도"}, confidence={})
    seeded_session.add_all([prev, cur])
    seeded_session.commit()

    from app.routers.compare import compare
    res = compare(current=cur.id, previous=prev.id, db=seeded_session)
    assert res.comparable is False
    assert "생략" in res.message
