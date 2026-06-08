"""P3 설득 리포트(F4) 검증 테스트.

PRD 10장 P3 완료 조건:
  Given recommendation, When POST /reports/generate,
  Then 5블록 생성·근거(④)는 source_refs만 인용.

설계 제약:
  - ④ 근거는 화이트리스트 출처(source_refs)만. 출처 환각 금지.
  - 작성 LLM ①②③⑤ / 검토 LLM 분리.
  - 효능 표현은 기능성 심사품에만.
  - 키 없으면 mock 으로 오프라인 동작.
"""
from app.models import Diagnosis, Ingredient, Recommendation
from app.services import evidence_lookup, report_service
from app.services.regulation_filter import _BANNED_ALWAYS
from tests.conftest import make_good_image

_BLOCK_KEYS = [
    "block1_diagnosis_link",
    "block2_efficacy",
    "block3_mechanism",
    "block4_evidence",
    "block5_usage",
]


def _make_recommendation(session, ingredient_name, indicator, grade, type_="추천"):
    """테스트용 진단 + 추천 1건을 만든다."""
    ing = session.query(Ingredient).filter(Ingredient.name == ingredient_name).first()
    diag = Diagnosis(
        user_id="u1",
        image_quality_q=0.9,
        scores={indicator: grade},
        confidence={indicator: "보통"},
    )
    session.add(diag)
    session.flush()
    rec = Recommendation(
        diagnosis_id=diag.id,
        ingredient_id=ing.id,
        rank=1,
        type=type_,
        target_indicator=indicator,
    )
    session.add(rec)
    session.flush()
    return rec, ing


def test_five_blocks_present(seeded_session):
    """5개 블록이 모두 생성된다."""
    rec, _ = _make_recommendation(seeded_session, "나이아신아마이드", "색소", "중등도")
    report = report_service.generate_for_recommendation(seeded_session, rec)
    for key in _BLOCK_KEYS:
        assert key in report
        assert report[key]  # 비어있지 않음


def test_evidence_only_from_source_refs(seeded_session):
    """[핵심] ④ 근거의 인용은 성분의 source_refs 안에서만 나온다(환각 금지)."""
    rec, ing = _make_recommendation(seeded_session, "나이아신아마이드", "색소", "중등도")
    report = report_service.generate_for_recommendation(seeded_session, rec)

    citations = report["block4_evidence"]["citations"]
    assert citations, "근거 인용이 있어야 한다"
    # 모든 인용은 반드시 화이트리스트 출처 안에 있어야 한다
    for c in citations:
        assert c in ing.source_refs, f"화이트리스트 밖 출처(환각): {c}"
    # 역으로 저장된 출처가 그대로 인용됐는지
    assert set(citations) == set(ing.source_refs)


def test_efficacy_gated_for_functional_only(seeded_session):
    """효능 표현은 기능성 심사품에만 허용된다."""
    # 나이아신아마이드 = 식약처 기능성 고시 → 허용
    rec_f, _ = _make_recommendation(seeded_session, "나이아신아마이드", "색소", "중등도")
    rep_f = report_service.generate_for_recommendation(seeded_session, rec_f)
    assert rep_f["efficacy_allowed"] is True

    # 비타민C(B등급, 기능성 고시 아님) → 효능 단정 불가
    rec_n, _ = _make_recommendation(seeded_session, "비타민C(아스코르빈산)", "색소", "중등도")
    rep_n = report_service.generate_for_recommendation(seeded_session, rec_n)
    assert rep_n["efficacy_allowed"] is False


def test_no_banned_medical_claims(seeded_session):
    """어떤 블록에도 의료적 단정·과장 표현이 남지 않는다."""
    rec, _ = _make_recommendation(seeded_session, "비타민C(아스코르빈산)", "색소", "중등도")
    report = report_service.generate_for_recommendation(seeded_session, rec)
    text = " ".join(
        report[k] for k in ["block1_diagnosis_link", "block2_efficacy",
                            "block3_mechanism", "block5_usage"]
    )
    for banned in _BANNED_ALWAYS:
        assert banned not in text, f"금지 표현이 남음: {banned}"


def test_writer_reviewer_separation_recorded(seeded_session):
    """검토(review) 결과가 리포트에 기록된다(작성·검토 분리의 증거)."""
    rec, _ = _make_recommendation(seeded_session, "나이아신아마이드", "색소", "중등도")
    report = report_service.generate_for_recommendation(seeded_session, rec)
    assert "review" in report
    assert "approved" in report["review"]
    assert "issues" in report["review"]


def test_works_without_api_key_mock(seeded_session):
    """API 키가 없으면 mock 모드로 동작한다(오프라인 데모)."""
    rec, _ = _make_recommendation(seeded_session, "나이아신아마이드", "색소", "중등도")
    report = report_service.generate_for_recommendation(seeded_session, rec)
    # 테스트 환경엔 키가 없으므로 mock 이어야 한다
    assert report["mode"] == "mock"


def test_report_is_cached(seeded_session):
    """한 번 생성하면 캐시되어 재호출 없이 같은 결과를 돌려준다."""
    rec, _ = _make_recommendation(seeded_session, "나이아신아마이드", "색소", "중등도")
    first = report_service.generate_for_recommendation(seeded_session, rec)
    # DB에 저장됨
    assert rec.report_5block is not None
    second = report_service.generate_for_recommendation(seeded_session, rec)
    assert first == second


def test_bridge_copy_generated(seeded_session):
    """납득의 다리(전환 카피)도 생성되며 과장 표현이 없다."""
    bridge = report_service.generate_bridge(["색소", "수분"])
    assert bridge
    for banned in _BANNED_ALWAYS:
        assert banned not in bridge


def test_p3_acceptance_given_recommendation_when_generate_then_five_blocks(
    seeded_session,
):
    """[P3 완료 조건 / PRD 10장]

    Given: 추천(recommendation)이 있고
    When:  리포트를 생성하면
    Then:  5블록이 생성되고, 근거(④)는 화이트리스트 출처(source_refs)만 인용한다.
    """
    # Given
    rec, ing = _make_recommendation(seeded_session, "나이아신아마이드", "색소", "중등도")

    # When
    report = report_service.generate_for_recommendation(seeded_session, rec)

    # Then (1) 5블록 모두 생성
    for key in _BLOCK_KEYS:
        assert key in report and report[key]
    # Then (2) ④ 근거는 화이트리스트 출처만 (검증 함수로 위반 0건)
    citations = report["block4_evidence"]["citations"]
    offending = evidence_lookup.validate_citations(ing, citations)
    assert offending == [], f"화이트리스트 밖 출처 발견: {offending}"


def test_foreign_source_is_caught_as_failure(seeded_session):
    """[요청 핵심] 화이트리스트에 없는 출처가 근거에 들어가면 '실패'로 잡힌다.

    실제 시스템은 source_refs만 쓰므로 환각이 구조적으로 불가능하지만,
    만약 가짜 출처가 섞이면 검증 함수가 반드시 위반으로 탐지해야 한다.
    """
    rec, ing = _make_recommendation(seeded_session, "나이아신아마이드", "색소", "중등도")
    report = report_service.generate_for_recommendation(seeded_session, rec)
    real_citations = report["block4_evidence"]["citations"]

    # (정상) 실제 생성된 근거는 위반이 없어야 한다
    assert evidence_lookup.validate_citations(ing, real_citations) == []

    # (오염 시뮬레이션) 지어낸 출처를 한 개 섞으면 → 반드시 위반으로 탐지
    tampered = real_citations + ["가짜 학술지 2099, 존재하지 않는 논문"]
    offending = evidence_lookup.validate_citations(ing, tampered)
    assert offending == ["가짜 학술지 2099, 존재하지 않는 논문"]
    assert len(offending) == 1  # 화이트리스트 밖 출처만 정확히 잡힘


def test_p3_acceptance_via_api(seeded_client):
    """[P3 완료 조건] 추천 → POST /reports/generate → 5블록 + 근거는 출처만."""
    # 진단 → 추천
    diag = seeded_client.post(
        "/diagnosis",
        files={"image": ("f.jpg", make_good_image(), "image/jpeg")},
        data={"consent_sensitive": "true"},
    ).json()
    rec_list = seeded_client.post(
        "/recommendations", json={"diagnosis_id": diag["id"]}
    ).json()
    assert rec_list["recommended"], "추천이 있어야 테스트 가능"
    rec_id = rec_list["recommended"][0]["id"]
    assert rec_id

    # 리포트 생성
    res = seeded_client.post("/reports/generate", json={"recommendation_id": rec_id})
    assert res.status_code == 200
    body = res.json()

    # 5블록 존재
    report = body["report"]
    for key in _BLOCK_KEYS:
        assert key in report
    # 납득의 다리
    assert body["bridge_copy"]
    # ④ 근거 인용이 존재(출처)
    assert report["block4_evidence"]["citations"]
