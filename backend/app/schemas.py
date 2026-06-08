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


# ── P2: 추천(F3) ────────────────────────────────────────────────
class RecommendationRequest(BaseModel):
    """추천 요청: 어떤 진단에 대한 추천인지."""

    diagnosis_id: str


class IngredientOut(BaseModel):
    """성분 정보(근거 포함)."""

    id: int
    name: str
    inci: str
    category: str
    evidence_tier: str = Field(..., description="근거 등급 A/B/C")
    source_refs: list[str] = Field(default_factory=list, description="공개 출처")

    model_config = {"from_attributes": True}


class RecommendationItem(BaseModel):
    """추천/참고 한 건."""

    id: str = Field("", description="추천 레코드 ID(리포트 생성에 사용)")
    rank: int
    type: str = Field(..., description="'추천'(화이트리스트) | '참고'(근거 제한적)")
    target_indicator: str = Field(..., description="선정 사유가 된 진단 지표")
    ingredient: IngredientOut
    note: str = Field("", description="참고 성분 안내 등")


class RecommendationListOut(BaseModel):
    """추천 결과 전체.

    설계 제약 3: 추천(화이트리스트)과 참고(근거 제한적)를 명확히 구분해 반환.
    """

    diagnosis_id: str
    concern_indicators: list[str] = Field(
        default_factory=list, description="관리가 필요한 지표"
    )
    recommended: list[RecommendationItem] = Field(default_factory=list)
    reference: list[RecommendationItem] = Field(default_factory=list)
    message: str = ""
