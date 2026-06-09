"""P2 추천 엔진(F3) 검증 테스트.

PRD 10장 P2 완료 조건:
  Given Diagnosis, When POST /recommendations, Then 화이트리스트 내 추천/참고 목록 산출.

설계 제약:
  - 추천(type=추천)은 화이트리스트(is_whitelisted=true)에서만.
  - 화이트리스트 밖은 참고(type=참고)로 구분, 효능 단정 금지.
  - 광고(AdListing)는 추천 순위에 개입하지 않는다.
"""
from app.models import Ingredient
from app.services import recommender
from tests.conftest import make_good_image

# 색소·수분 둘 다 관리가 필요한 진단 등급(테스트용 고정값)
CONCERN_SCORES = {
    "색소": "중등도",
    "수분": "낮음",
    "주름": "양호",
    "탄력": "양호",
    "모공": "양호",
}


def test_recommended_only_from_whitelist(seeded_session):
    """[제약 3] 추천 후보는 화이트리스트 성분에서만 나온다."""
    result = recommender.generate(seeded_session, "diag-1", CONCERN_SCORES)

    assert result["recommended"], "추천 목록이 비어 있으면 안 됨"
    for item in result["recommended"]:
        assert item["type"] == "추천"
        assert item["ingredient"].is_whitelisted is True


def test_reference_only_non_whitelist(seeded_session):
    """[제약 3] 참고 성분은 화이트리스트 밖 성분이며 효능 단정 문구가 없다."""
    result = recommender.generate(seeded_session, "diag-1", CONCERN_SCORES)

    assert result["reference"], "참고 목록(감초·알로에 등)이 있어야 함"
    ref_names = {item["ingredient"].name for item in result["reference"]}
    assert "감초추출물" in ref_names
    assert "알로에베라추출물" in ref_names
    for item in result["reference"]:
        assert item["type"] == "참고"
        assert item["ingredient"].is_whitelisted is False
        # 효능을 단정하지 않고, 근거가 제한적임을 명시하는 안내가 있어야 한다
        assert "단정하지" in item["note"]
        assert "근거" in item["note"]


def test_healthy_indicator_not_recommended(seeded_session):
    """양호/충분 등급(관리 불필요)은 추천 대상에서 제외된다."""
    healthy = {k: "양호" for k in CONCERN_SCORES}
    healthy["수분"] = "충분"
    result = recommender.generate(seeded_session, "diag-1", healthy)
    assert result["recommended"] == []
    assert result["concern_indicators"] == []


def test_ranks_are_unique_and_ordered(seeded_session):
    """추천이 참고보다 먼저, rank는 1부터 고유하게 매겨진다."""
    result = recommender.generate(seeded_session, "diag-1", CONCERN_SCORES)
    all_items = result["recommended"] + result["reference"]
    ranks = [i["rank"] for i in all_items]
    assert ranks == sorted(ranks)
    assert len(ranks) == len(set(ranks))  # 중복 없음
    # 추천의 최대 rank < 참고의 최소 rank
    if result["recommended"] and result["reference"]:
        assert max(i["rank"] for i in result["recommended"]) < min(
            i["rank"] for i in result["reference"]
        )


def test_evidence_tier_priority(seeded_session):
    """근거 등급이 높은(A) 성분이 더 앞 순위에 온다(같은 지표 내)."""
    result = recommender.generate(seeded_session, "diag-1", CONCERN_SCORES)
    # 색소 추천 중 1순위는 A등급(나이아신아마이드 또는 알부틴)이어야 함
    pigment = [
        i for i in result["recommended"] if i["target_indicator"] == "색소"
    ]
    assert pigment
    assert pigment[0]["ingredient"].evidence_tier == "A"


def test_ads_do_not_affect_ranking(seeded_session):
    """[제약 5] 추천 결과는 오직 성분(Ingredient)에서만 나온다(광고 미개입).

    AdListing 표는 P2에 존재하지도 않으며, 추천 엔진은 Ingredient만 조회한다.
    여기서는 모든 추천/참고 항목이 실제 Ingredient 행과 1:1 대응함을 확인한다.
    """
    result = recommender.generate(seeded_session, "diag-1", CONCERN_SCORES)
    for item in result["recommended"] + result["reference"]:
        ing = seeded_session.get(Ingredient, item["ingredient"].id)
        assert ing is not None
        # 추천/참고 구분은 오직 is_whitelisted 값으로만 결정된다
        expected = "추천" if ing.is_whitelisted else "참고"
        assert item["type"] == expected


def test_p2_acceptance_via_api(seeded_client):
    """[P2 완료 조건] 진단 → POST /recommendations → 추천/참고 목록 산출(API 통합)."""
    # Given: 진단 생성
    diag = seeded_client.post(
        "/diagnosis",
        files={"image": ("face.jpg", make_good_image(), "image/jpeg")},
        data={
            "consent_sensitive": "true",
            "stage2_4_context": '{"햇빛노출": "많음"}',
        },
    ).json()

    # When: 추천 요청
    res = seeded_client.post("/recommendations", json={"diagnosis_id": diag["id"]})

    # Then: 성공 + 추천/참고 구분된 목록
    assert res.status_code == 200
    body = res.json()
    assert body["diagnosis_id"] == diag["id"]
    # 추천은 모두 '추천', 참고는 모두 '참고'
    assert all(i["type"] == "추천" for i in body["recommended"])
    assert all(i["type"] == "참고" for i in body["reference"])
    # 추천 항목은 근거 출처를 동반한다
    for i in body["recommended"]:
        assert i["ingredient"]["source_refs"]
        assert i["ingredient"]["evidence_tier"] in {"A", "B", "C"}


def test_p2_acceptance_given_diagnosis_when_recommend_then_whitelist_lists(
    seeded_session,
):
    """[P2 완료 조건 / PRD 10장]

    Given: 진단 결과(등급)가 있고
    When:  추천을 생성하면
    Then:  화이트리스트 내 '추천' 목록과 '참고' 목록이 구분되어 산출된다.
    """
    # Given — 색소·수분 관리가 필요한 진단 등급
    scores = CONCERN_SCORES

    # When — 추천 생성
    result = recommender.generate(seeded_session, "diag-accept", scores)

    # Then — 추천/참고가 분리되어 나오고, 추천은 화이트리스트에서만 나온다
    assert result["recommended"], "추천 목록이 산출되어야 한다"
    assert result["reference"], "참고 목록도 함께 산출되어야 한다"
    for item in result["recommended"]:
        assert item["type"] == "추천"
        assert item["ingredient"].is_whitelisted is True
        assert item["ingredient"].source_refs  # 근거 출처 동반
    for item in result["reference"]:
        assert item["type"] == "참고"
        assert item["ingredient"].is_whitelisted is False


def test_non_whitelist_never_misclassified_as_recommended(seeded_session):
    """[핵심 안전장치] 화이트리스트 밖 성분은 '추천'으로 절대 분류되지 않는다.

    모든 지표를 최고 심각도(중증/낮음)로 두어 '모든 성분'이 후보가 되는
    극단 상황에서도, 근거 제한 성분(감초·알로에)은 추천이 아니라 참고에만 들어가야 한다.
    """
    # 모든 지표를 관리 필요 최고 등급으로 → 전 성분이 후보가 되는 상황
    extreme = {
        "색소": "중증",
        "주름": "중증",
        "탄력": "중증",
        "모공": "중증",
        "수분": "낮음",
    }
    result = recommender.generate(seeded_session, "diag-extreme", extreme)

    recommended_names = {i["ingredient"].name for i in result["recommended"]}
    reference_names = {i["ingredient"].name for i in result["reference"]}

    # (1) 추천 목록의 모든 성분은 반드시 화이트리스트(true)여야 한다
    for item in result["recommended"]:
        assert item["ingredient"].is_whitelisted is True, (
            f"화이트리스트 밖 성분이 추천에 섞임: {item['ingredient'].name}"
        )

    # (2) 근거 제한 성분(화이트리스트 밖)은 추천에 절대 없고, 참고에만 있어야 한다
    for non_wl in ("감초추출물", "알로에베라추출물"):
        assert non_wl not in recommended_names  # 추천 오분류 금지
        assert non_wl in reference_names         # 참고로는 노출

    # (3) 후보가 된 모든 성분은 빠짐없이 추천 또는 참고 둘 중 하나로 분류된다
    assert recommended_names.isdisjoint(reference_names)  # 중복 분류 금지


def test_core_concern_ingredients_come_first(seeded_session):
    """핵심 고민(가장 심한 지표)에 맞는 성분이 추천 목록 맨 위에 온다."""
    # 색소가 가장 심각(중증), 수분은 약함(보통)
    scores = {
        "색소": "중증",
        "수분": "보통",
        "주름": "양호",
        "탄력": "양호",
        "모공": "양호",
    }
    result = recommender.generate(seeded_session, "diag-core", scores)

    # 핵심 고민 1순위는 색소
    assert result["concern_indicators"][0] == "색소"
    # 추천 1순위 성분도 색소를 겨냥한 것이어야 한다
    assert result["recommended"][0]["target_indicator"] == "색소"


def test_get_recommendations_after_create(seeded_client):
    """생성한 추천 목록을 다시 조회할 수 있다."""
    diag = seeded_client.post(
        "/diagnosis",
        files={"image": ("face.jpg", make_good_image(), "image/jpeg")},
        data={"consent_sensitive": "true"},
    ).json()
    seeded_client.post("/recommendations", json={"diagnosis_id": diag["id"]})

    res = seeded_client.get(f"/recommendations/{diag['id']}")
    assert res.status_code == 200
    assert res.json()["diagnosis_id"] == diag["id"]
