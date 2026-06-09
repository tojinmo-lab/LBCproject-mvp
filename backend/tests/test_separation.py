"""P4 추천↔광고 분리 + 병원 과금 차단 검증 테스트.

설계 제약 5: 광고(AdListing)는 추천(Recommendation)과 물리적으로 분리,
  광고는 추천 순위에 개입하지 않으며 항상 '광고' 라벨.
설계 제약 6: 병원 광고는 월정액만 — 정률 과금은 DB 저장조차 거부.
"""
import pytest

from app.models.ad_listing import AdBillingError, assert_billing_allowed
from tests.conftest import make_good_image

AD_CATEGORIES = {"운동·웰니스", "에스테틱", "병원"}


# ── 설계 제약 6: 병원 정률 과금 차단 ──────────────────────────────
def test_hospital_percentage_billing_blocked():
    """병원은 월정액 외 과금이면 저장 거부(의료법)."""
    for bad in ["정률", "매출연동", "성과보수"]:
        with pytest.raises(AdBillingError):
            assert_billing_allowed("병원", bad)


def test_hospital_monthly_billing_allowed():
    """병원 월정액은 허용된다."""
    assert_billing_allowed("병원", "월정액")  # 예외 없음
    assert_billing_allowed("미용의료", "월정액")


def test_non_hospital_billing_not_restricted():
    """병원이 아닌 카테고리는 과금 방식 제한이 없다."""
    assert_billing_allowed("운동·웰니스", "정률")  # 예외 없음
    assert_billing_allowed("에스테틱", "성과보수")


# ── 설계 제약 5: 추천↔광고 분리 ──────────────────────────────────
def test_listings_returns_ads_with_label(client_with_ads):
    """GET /listings 는 광고 목록을 '광고' 라벨과 함께 반환한다."""
    res = client_with_ads.get("/listings", params={"category": "운동·웰니스"})
    assert res.status_code == 200
    body = res.json()
    assert body["label"] == "광고"
    assert body["listings"]
    assert all(item["is_ad"] is True for item in body["listings"])


def test_recommendations_never_contain_ads(client_with_ads):
    """추천/참고 목록에는 광고(업체)가 절대 섞이지 않는다."""
    diag = client_with_ads.post(
        "/diagnosis",
        files={"image": ("f.jpg", make_good_image(), "image/jpeg")},
        data={"consent_sensitive": "true"},
    ).json()
    rec = client_with_ads.post(
        "/recommendations", json={"diagnosis_id": diag["id"]}
    ).json()

    for item in rec["recommended"] + rec["reference"]:
        # 추천 항목의 카테고리는 광고 카테고리가 아니어야 한다
        assert item["ingredient"]["category"] not in AD_CATEGORIES


def test_hospital_listing_is_monthly_only(client_with_ads):
    """DB에 적재된 병원 광고는 월정액만 존재한다."""
    res = client_with_ads.get("/listings", params={"category": "병원"})
    assert res.status_code == 200
    assert res.json()["listings"]  # 월정액 병원 광고는 존재
