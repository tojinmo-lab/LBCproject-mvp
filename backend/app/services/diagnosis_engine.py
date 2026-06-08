"""AI① 진단 엔진 — 지표별 '등급' 분류.

⚠️ 매우 중요한 설계 제약
  - 출력은 절대 점수가 아니라 '등급'이다. (예: "색소: 중등도")
  - 이 모듈은 '추론(예측)만' 한다. 학습/재학습 코드는 없다. (설계 제약 7)
  - 여러 신호를 가중합해 정밀 점수를 만드는 '융합'을 하지 않는다. (설계 제약 2)
    → 모델이 내놓는 0~1 값을 지표별로 '등급 구간'에 넣을 뿐, 점수화·합산하지 않는다.

실제 모델
  - EfficientNet-B0 (NIA 피부 측정 데이터로 학습·파인튜닝, ai_models/face_model/).
  - 출력 6개(0~1): acne, pore, wrinkle, pigmentation, moisture, elasticity.
    이 중 PRD 5개 지표(색소·주름·탄력·수분·모공)만 사용한다(acne 제외).
  - 모델 파일/torch 가 없으면 자동으로 임시(stub) 추론으로 안전하게 대체한다.
"""
import hashlib
import io
from pathlib import Path

from app.config import DIAGNOSIS_INDICATORS

# ── 모델 파일 경로 ────────────────────────────────────────────────
_MODEL_PATH = (
    Path(__file__).resolve().parent.parent.parent
    / "ai_models"
    / "face_model"
    / "face_efficientnet_b0_ft.pt"
)

# 모델 출력 컬럼 순서 (학습 시 정의)
_MODEL_COL = {
    "acne": 0,
    "pore": 1,
    "wrinkle": 2,
    "pigmentation": 3,
    "moisture": 4,
    "elasticity": 5,
}
# PRD 지표(한글) → 모델 영문 컬럼
_IND_MAP = {
    "색소": "pigmentation",
    "주름": "wrinkle",
    "탄력": "elasticity",
    "수분": "moisture",
    "모공": "pore",
}

# 등급 어휘
_SEVERITY_GRADES = ["양호", "경도", "중등도", "중증"]   # 값↑ = 노화 심함
_MOISTURE_GRADES = ["충분", "보통", "낮음"]             # 값↑ = 더 건조

_model_cache = None


# ── 0~1 값 → 등급 변환 (점수화가 아니라 '구간 분류') ──────────────
def _to_severity_grade(value: float) -> str:
    if value < 0.25:
        return "양호"
    if value < 0.50:
        return "경도"
    if value < 0.75:
        return "중등도"
    return "중증"


def _to_moisture_grade(value: float) -> str:
    # 모델의 moisture 출력은 '노화(건조) 정도'이므로 값이 클수록 수분이 낮다.
    if value < 0.33:
        return "충분"
    if value < 0.66:
        return "보통"
    return "낮음"


def _grade_scale(indicator: str) -> list[str]:
    return _MOISTURE_GRADES if indicator == "수분" else _SEVERITY_GRADES


def _confidence_from_q(q: float) -> str:
    """이미지 품질 Q → 신뢰 수준(낮음/보통/높음). 점수에는 손대지 않는다."""
    if q >= 0.60:
        return "높음"
    if q >= 0.35:
        return "보통"
    return "낮음"


# ── 실제 모델 로드/추론 ──────────────────────────────────────────
def _load_model():
    global _model_cache
    if _model_cache is not None:
        return _model_cache

    import timm
    import torch
    import torch.nn as nn

    model = timm.create_model("efficientnet_b0", pretrained=False, num_classes=6)
    in_f = model.classifier.in_features
    model.classifier = nn.Sequential(nn.Linear(in_f, 6), nn.Sigmoid())
    model.load_state_dict(
        torch.load(str(_MODEL_PATH), map_location="cpu", weights_only=True)
    )
    model.eval()
    _model_cache = model
    return model


def _predict_raw(image_bytes: bytes) -> dict:
    """이미지 → 지표별 0~1 원시 출력(추론 전용)."""
    import torch
    from PIL import Image
    from torchvision import transforms

    tf = transforms.Compose(
        [
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(
                [0.485, 0.456, 0.406], [0.229, 0.224, 0.225]
            ),
        ]
    )

    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    tensor = tf(img).unsqueeze(0)

    model = _load_model()
    with torch.no_grad():
        out = model(tensor)[0]  # shape (6,), 0~1

    return {eng: float(out[col]) for eng, col in _MODEL_COL.items()}


# ── 임시(stub) 추론 — 모델/torch 가 없을 때 안전 대체 ─────────────
def _stub_infer(image_bytes: bytes, base_conf: str) -> dict:
    """같은 사진이면 항상 같은 등급(재현성). 학습 코드 없음."""
    digest = hashlib.sha256(image_bytes).digest()
    scores, confidence = {}, {}
    for i, indicator in enumerate(DIAGNOSIS_INDICATORS):
        scale = _grade_scale(indicator)
        scores[indicator] = scale[digest[i % len(digest)] % len(scale)]
        confidence[indicator] = base_conf
    return {"scores": scores, "confidence": confidence, "mode": "stub"}


# ── 외부 진입점 ──────────────────────────────────────────────────
def infer(image_bytes: bytes, quality_q: float) -> dict:
    """사진과 품질 점수를 받아 5개 지표의 등급·신뢰도를 추론한다.

    반환: {
        "scores": {"색소": "중등도", ...},   # 등급(절대 점수 아님)
        "confidence": {"색소": "보통", ...},  # 지표별 신뢰 수준
        "mode": "real" | "stub",             # 어떤 경로로 추론했는지
    }
    """
    base_conf = _confidence_from_q(quality_q)

    # 모델 파일이 없으면 바로 임시 추론
    if not _MODEL_PATH.exists():
        return _stub_infer(image_bytes, base_conf)

    try:
        raw = _predict_raw(image_bytes)
    except Exception:
        # torch 미설치·이미지 손상 등 어떤 이유로든 실패하면 안전하게 대체
        return _stub_infer(image_bytes, base_conf)

    scores, confidence = {}, {}
    for indicator in DIAGNOSIS_INDICATORS:
        value = raw[_IND_MAP[indicator]]
        if indicator == "수분":
            scores[indicator] = _to_moisture_grade(value)
        else:
            scores[indicator] = _to_severity_grade(value)
        confidence[indicator] = base_conf

    return {"scores": scores, "confidence": confidence, "mode": "real"}
