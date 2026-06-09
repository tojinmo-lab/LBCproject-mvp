"""P1 완료 조건 검증 테스트.

PRD 10장 P1: Given 이미지 업로드, When POST /diagnosis, Then scores·Q 반환.
설계 제약: 절대 점수 금지(등급+신뢰도), 극저품질만 재촬영, 추론 전용.
"""
import pytest

from app.config import DIAGNOSIS_INDICATORS
from app.services.diagnosis_engine import _MODEL_PATH, infer
from tests.conftest import make_bad_image, make_good_image

# 허용된 등급 어휘 (이 밖의 값이 나오면 안 됨)
ALLOWED_GRADES = {"양호", "경도", "중등도", "중증", "충분", "보통", "낮음"}
ALLOWED_CONFIDENCE = {"낮음", "보통", "높음"}


def test_p1_acceptance_given_image_when_diagnose_then_scores_and_q(client):
    """[P1 완료 조건 / PRD 10장]

    Given: 사용자가 이미지를 업로드하고
    When:  POST /diagnosis 로 진단을 요청하면
    Then:  지표별 등급(scores)과 이미지 품질(Q)이 반환된다.
    """
    # Given — 분석 가능한 이미지 준비
    image = make_good_image()

    # When — 진단 요청
    res = client.post(
        "/diagnosis",
        files={"image": ("face.jpg", image, "image/jpeg")},
        data={"consent_sensitive": "true"},
    )

    # Then — 요청 성공 + 등급(scores) + 품질(Q) 반환
    assert res.status_code == 200
    body = res.json()

    # (1) 품질 Q 반환 (0.0~1.0)
    assert "image_quality_q" in body
    assert 0.0 <= body["image_quality_q"] <= 1.0

    # (2) 5개 지표의 '등급' 반환 (절대 점수가 아님)
    assert set(body["scores"].keys()) == set(DIAGNOSIS_INDICATORS)
    for grade in body["scores"].values():
        assert grade in ALLOWED_GRADES   # 허용된 등급 어휘
        assert not str(grade).isdigit()  # 숫자 점수면 실패

    # (3) 화면 표시값에는 '(추정)' 표기 + 지표별 신뢰도 동반
    assert all(v.endswith("(추정)") for v in body["scores_display"].values())
    assert all(c in ALLOWED_CONFIDENCE for c in body["confidence"].values())


def test_health(client):
    """서버 상태확인 API가 동작한다."""
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_post_diagnosis_returns_scores_and_q(client):
    """[완료 조건] 이미지 업로드 → 등급(scores)과 품질(Q)이 반환된다."""
    res = client.post(
        "/diagnosis",
        files={"image": ("face.jpg", make_good_image(), "image/jpeg")},
        data={"consent_sensitive": "true"},
    )
    assert res.status_code == 200
    body = res.json()

    # Q 반환 확인 (0.0~1.0)
    assert 0.0 <= body["image_quality_q"] <= 1.0
    # 5개 지표 등급 모두 반환
    assert set(body["scores"].keys()) == set(DIAGNOSIS_INDICATORS)
    # 양호한 이미지이므로 재촬영 안내 없음
    assert body["needs_recapture"] is False


def test_scores_are_grades_not_absolute_numbers(client):
    """[설계 제약 1] 결과는 절대 점수가 아니라 '등급 + 신뢰도'다."""
    res = client.post(
        "/diagnosis",
        files={"image": ("face.jpg", make_good_image(), "image/jpeg")},
        data={"consent_sensitive": "true"},
    )
    body = res.json()

    for indicator, grade in body["scores"].items():
        # 문자열 등급이어야 하고, 숫자(점수)면 안 된다
        assert isinstance(grade, str)
        assert grade in ALLOWED_GRADES
        assert not grade.isdigit()

    # 화면 표시값은 '(추정)'이 붙는다
    for display in body["scores_display"].values():
        assert display.endswith("(추정)")

    # 신뢰도는 낮음/보통/높음 중 하나
    for conf in body["confidence"].values():
        assert conf in ALLOWED_CONFIDENCE


def test_same_image_gives_same_result(client):
    """[추론 전용/재현성] 같은 사진은 항상 같은 등급을 낸다."""
    img = make_good_image()
    r1 = client.post(
        "/diagnosis",
        files={"image": ("a.jpg", img, "image/jpeg")},
        data={"consent_sensitive": "true"},
    )
    r2 = client.post(
        "/diagnosis",
        files={"image": ("a.jpg", img, "image/jpeg")},
        data={"consent_sensitive": "true"},
    )
    assert r1.json()["scores"] == r2.json()["scores"]


def test_low_quality_triggers_recapture(client):
    """[설계 제약 1] 극저품질(얼굴 미검출·심한 흐림)에만 재촬영 안내."""
    res = client.post(
        "/diagnosis",
        files={"image": ("bad.jpg", make_bad_image(), "image/jpeg")},
        data={"consent_sensitive": "true"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["needs_recapture"] is True
    assert body["scores"] == {}  # 진단을 진행하지 않음


def test_consent_required(client):
    """민감정보 미동의 시 진단을 막는다(개인정보 보호)."""
    res = client.post(
        "/diagnosis",
        files={"image": ("face.jpg", make_good_image(), "image/jpeg")},
        data={"consent_sensitive": "false"},
    )
    assert res.status_code == 403


def test_get_diagnosis_by_id(client):
    """저장된 진단을 ID로 다시 조회할 수 있다."""
    created = client.post(
        "/diagnosis",
        files={"image": ("face.jpg", make_good_image(), "image/jpeg")},
        data={"consent_sensitive": "true"},
    ).json()

    res = client.get(f"/diagnosis/{created['id']}")
    assert res.status_code == 200
    assert res.json()["id"] == created["id"]
    assert res.json()["scores"] == created["scores"]


def test_survey_adjust_uses_history_and_sensitivity():
    """[설계 제약 2] Stage1 보정이 기왕력·민감도까지 규칙 기반으로 반영한다."""
    from app.services.survey_adjust import adjust

    scores = {"색소": "경도", "수분": "보통", "주름": "양호", "탄력": "양호", "모공": "양호"}
    confidence = {k: "보통" for k in scores}
    result = adjust(
        scores,
        confidence,
        {"피부타입": "건성", "민감도": "높음", "기왕력": "색소(기미·잡티)"},
    )
    # 색소 기왕력 → 색소 한 단계 상향(경도→중등도)
    assert result["scores"]["색소"] == "중등도"
    # 건성 → 수분 한 단계 건조(보통→낮음)
    assert result["scores"]["수분"] == "낮음"
    # 민감도 높음 메모가 남는다(점수 융합 아님)
    assert any("민감도" in n for n in result["notes"])


@pytest.mark.skipif(
    not _MODEL_PATH.exists(), reason="학습된 모델 파일이 없으면 건너뜀(임시 추론 사용)"
)
def test_real_model_is_used():
    """모델 파일이 있으면 임시(stub)가 아니라 실제 모델로 추론한다."""
    result = infer(make_good_image(), quality_q=0.9)
    assert result["mode"] == "real"
    # 실제 모델도 '등급'만 출력(절대 점수 아님)
    for grade in result["scores"].values():
        assert grade in ALLOWED_GRADES


def test_stage1_adjustment_accepted(client):
    """[설계 제약 2] Stage1 자기보고를 받아 규칙 기반 해석 보정에 사용한다."""
    res = client.post(
        "/diagnosis",
        files={"image": ("face.jpg", make_good_image(), "image/jpeg")},
        data={
            "consent_sensitive": "true",
            "stage1_state": '{"피부타입": "건성", "민감도": "높음"}',
            "stage2_4_context": '{"햇빛노출": "많음"}',
        },
    )
    assert res.status_code == 200
    # 수분은 여전히 '등급' 어휘 안에 있어야 한다(점수화되지 않음)
    assert res.json()["scores"]["수분"] in ALLOWED_GRADES
