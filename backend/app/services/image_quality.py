"""이미지 품질(Q) 산출.

설계 제약 1: 품질이 '극히 낮을 때(얼굴 미검출·심한 흐림)'에만 재촬영을 안내하고,
그 외에는 진행하며 신뢰도만 표시한다.

주의: 여기 계산은 사진의 '분석 적합도'를 보는 보조 지표이며,
진단 등급 자체를 만들지 않는다. (실제 얼굴 검출기는 추후 교체 가능)
"""
import io

from PIL import Image, ImageFilter, ImageStat

from app.config import QUALITY_RECAPTURE_THRESHOLD


def assess_quality(image_bytes: bytes) -> dict:
    """이미지 바이트를 받아 품질을 평가한다.

    반환: {
        "q": 0.0~1.0,            # 품질 점수
        "face_detected": bool,   # 얼굴(분석 대상)으로 볼 수 있는지(휴리스틱)
        "needs_recapture": bool, # 재촬영 안내 여부
        "reason": str,           # 사유(안내문)
    }
    """
    # 1) 이미지를 열 수 없으면 = 분석 불가 → 재촬영
    try:
        img = Image.open(io.BytesIO(image_bytes))
        img.load()
    except Exception:
        return {
            "q": 0.0,
            "face_detected": False,
            "needs_recapture": True,
            "reason": "이미지를 읽을 수 없습니다. 다시 촬영해주세요.",
        }

    gray = img.convert("L")
    width, height = gray.size

    # 2) 밝기(0~1): 너무 어둡거나 밝으면 품질 저하
    brightness = ImageStat.Stat(gray).mean[0] / 255.0
    brightness_score = 1.0 - abs(brightness - 0.5) * 2  # 0.5(중간)일 때 최고
    brightness_score = max(0.0, brightness_score)

    # 3) 선명도(0~1): 가장자리(엣지)의 분산이 클수록 또렷함 → 흐릿하면 낮음
    edges = gray.filter(ImageFilter.FIND_EDGES)
    sharpness_raw = ImageStat.Stat(edges).stddev[0]
    sharpness_score = min(1.0, sharpness_raw / 60.0)

    # 4) 해상도(0~1): 너무 작으면 얼굴 분석 부적합
    min_side = min(width, height)
    resolution_score = min(1.0, min_side / 256.0)

    # 종합 품질 Q (분석 적합도 — 진단 점수와 무관한 보조 지표)
    q = round(
        0.45 * sharpness_score
        + 0.30 * resolution_score
        + 0.25 * brightness_score,
        3,
    )

    # 5) 얼굴(분석 대상) 검출 휴리스틱:
    #    너무 작거나, 거의 균일(빈 화면)하거나, 극심히 흐리면 미검출로 간주.
    face_detected = (min_side >= 64) and (sharpness_raw > 3.0)

    # 6) 재촬영 안내는 '극저품질'에만: 얼굴 미검출 또는 Q가 임계값 미만
    needs_recapture = (not face_detected) or (q < QUALITY_RECAPTURE_THRESHOLD)

    if needs_recapture:
        reason = "얼굴이 잘 보이도록 밝은 곳에서 다시 촬영해주세요."
    else:
        reason = "분석을 진행합니다."

    return {
        "q": q,
        "face_detected": face_detected,
        "needs_recapture": needs_recapture,
        "reason": reason,
    }
