"""P5 완료 조건 E2E 인수 테스트.

money funnel 한 바퀴 + 피드백 루프:
  진단 → 추천 → 5블록 리포트 → 피드백 로깅 → 기초 집계
그리고 광고는 추천과 분리되어 별도 조회된다.
"""
from tests.conftest import make_good_image


def test_full_funnel_with_feedback_loop(client_with_ads):
    c = client_with_ads

    # 1) 진단 (등급·품질 반환)
    diag = c.post(
        "/diagnosis",
        files={"image": ("f.jpg", make_good_image(), "image/jpeg")},
        data={"consent_sensitive": "true"},
    ).json()
    assert 0.0 <= diag["image_quality_q"] <= 1.0
    assert diag["scores"]

    # 2) 추천 (화이트리스트 내 추천/참고)
    rec = c.post("/recommendations", json={"diagnosis_id": diag["id"]}).json()
    assert rec["recommended"]
    rec_id = rec["recommended"][0]["id"]

    # 3) 5블록 리포트 (근거는 출처만)
    rep = c.post("/reports/generate", json={"recommendation_id": rec_id}).json()
    assert rep["report"]["block4_evidence"]["citations"]

    # 4) 피드백 로깅 (조회/클릭/만족도)
    for ev, val in [("조회", {}), ("클릭", {}), ("만족도", {"rating": "up"})]:
        r = c.post("/feedback", json={"event_type": ev, "recommendation_id": rec_id, "value": val})
        assert r.status_code == 200

    # 5) 기초 집계에 반영
    stats = c.get("/feedback/stats").json()
    assert stats["total_events"] >= 3
    assert any(row["clicks"] >= 1 for row in stats["by_recommendation"])

    # 6) 광고는 추천과 분리되어 별도 API로만 조회된다
    ads = c.get("/listings", params={"category": "운동·웰니스"}).json()
    assert ads["label"] == "광고"
    assert ads["listings"]


def test_p5_acceptance_event_logging_and_aggregation(seeded_client):
    """[P5 완료 조건 / PRD 10장]

    Given: 사용자 액션이 발생하고
    When:  핵심 흐름(진단→추천→리포트)을 거쳐 피드백을 기록하면
    Then:  FeedbackEvent가 로깅되고 기초 집계(채택률·만족도)에 반영된다.
    """
    # Given/When — 핵심 흐름
    diag = seeded_client.post(
        "/diagnosis",
        files={"image": ("f.jpg", make_good_image(), "image/jpeg")},
        data={"consent_sensitive": "true"},
    ).json()
    rec = seeded_client.post("/recommendations", json={"diagnosis_id": diag["id"]}).json()
    rec_id = rec["recommended"][0]["id"]
    seeded_client.post("/reports/generate", json={"recommendation_id": rec_id})

    # 집계 시작점
    before = seeded_client.get("/feedback/stats").json()["total_events"]

    # 이벤트 로깅 (조회 2 · 구매 1 · 만족도 👍 1)
    seeded_client.post("/feedback", json={"event_type": "조회", "recommendation_id": rec_id})
    seeded_client.post("/feedback", json={"event_type": "조회", "recommendation_id": rec_id})
    seeded_client.post("/feedback", json={"event_type": "구매", "recommendation_id": rec_id})
    seeded_client.post("/feedback", json={"event_type": "만족도", "recommendation_id": rec_id, "value": {"rating": "up"}})

    # Then — 로깅 확인(이벤트 수 증가) + 기초 집계 반영
    stats = seeded_client.get("/feedback/stats").json()
    assert stats["total_events"] == before + 4
    row = next(r for r in stats["by_recommendation"] if r["views"] >= 2)
    assert row["adoption_rate"] == 0.5      # (클릭0+구매1)/조회2
    assert row["satisfaction_rate"] == 1.0  # 👍 1/1
    # 진단 모델 재학습 미사용 명시
    assert "재학습" in stats["note"]
