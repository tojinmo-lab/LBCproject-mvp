"""API 입출력 데이터 형식 정의(Pydantic).

여기서 정한 모양과 다른 데이터가 들어오면 FastAPI가 자동으로 막아준다.
"""
from datetime import datetime

from pydantic import BaseModel, Field


class DiagnosisResult(BaseModel):
    """진단 결과 응답 형식.

    설계 제약 1: 절대 점수가 아니라 '등급 + 신뢰도'로 출력한다.
    """

    id: str
    user_id: str

    image_quality_q: float = Field(..., description="이미지 품질 점수 0.0~1.0")

    # 등급(원본). 예: {"색소": "중등도"}
    scores: dict[str, str]
    # 화면 표시용 등급. 예: {"색소": "중등도(추정)"}
    scores_display: dict[str, str]
    # 지표별 신뢰 수준. 예: {"색소": "보통"}
    confidence: dict[str, str]

    # 극저품질일 때만 True (얼굴 미검출·심한 흐림)
    needs_recapture: bool
    # 사용자에게 보여줄 안내 문구
    message: str

    created_at: datetime

    # SQLAlchemy 객체에서도 바로 변환 가능하게
    model_config = {"from_attributes": True}
