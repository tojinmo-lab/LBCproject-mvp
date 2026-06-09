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


# ── P3: 5블록 설득 리포트(F4) ────────────────────────────────────
class ReportEvidence(BaseModel):
    """④ 근거 블록 — 화이트리스트 출처만(LLM 미개입)."""

    citations: list[str] = Field(default_factory=list)
    evidence_tier: str = ""
    note: str = ""


class FiveBlockReport(BaseModel):
    """5블록 설득 리포트."""

    block1_diagnosis_link: str = Field(..., description="① 진단연결")
    block2_efficacy: str = Field(..., description="② 효능")
    block3_mechanism: str = Field(..., description="③ 원리+모식도")
    block4_evidence: ReportEvidence = Field(..., description="④ 근거(출처만)")
    block5_usage: str = Field(..., description="⑤ 사용맥락")
    efficacy_allowed: bool = Field(..., description="효능 표현 허용 여부(기능성 심사품)")
    review: dict = Field(default_factory=dict, description="검토 결과(승인·이슈)")
    mode: str = Field("mock", description="real(실제 호출) | mock(키 없음)")


class ReportGenerateRequest(BaseModel):
    recommendation_id: str
    force: bool = Field(False, description="캐시 무시하고 재생성")


class ReportGenerateResponse(BaseModel):
    recommendation_id: str
    ingredient_name: str
    target_indicator: str
    report: FiveBlockReport
    bridge_copy: str = Field("", description="1→2단계 전환 카피(납득의 다리)")


# ── P4: 광고 영역(AdListing) — 추천과 분리 ────────────────────────
class AdListingOut(BaseModel):
    """광고 1건. 항상 is_ad=true('광고' 라벨)."""

    id: str
    partner_name: str
    category: str
    content: dict = Field(default_factory=dict)
    is_ad: bool = True

    model_config = {"from_attributes": True}


class AdListingResponse(BaseModel):
    """카테고리별 광고 목록(추천과 별도)."""

    category: str
    label: str = Field("광고", description="항상 '광고' 라벨")
    listings: list[AdListingOut] = Field(default_factory=list)


# ── P5: 피드백(F6) ───────────────────────────────────────────────
class FeedbackRequest(BaseModel):
    """사용자 액션 1건 기록."""

    event_type: str = Field(..., description="조회|클릭|구매|미션완료|만족도|재진단변화")
    recommendation_id: str | None = Field(None, description="추천 ID(광고 아님)")
    user_id: str | None = None
    value: dict = Field(default_factory=dict, description="만족도(👍/👎)·미션명 등")


class FeedbackOut(BaseModel):
    id: str
    event_type: str
    recommendation_id: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class RecoStat(BaseModel):
    """(상태→추천)별 기초 집계 한 줄."""

    indicator: str
    ingredient: str
    views: int = 0
    clicks: int = 0
    purchases: int = 0
    adoption_rate: float = Field(0.0, description="채택률 = (클릭+구매)/조회")
    satisfaction_up: int = 0
    satisfaction_total: int = 0
    satisfaction_rate: float = Field(0.0, description="만족도 = 👍/(👍+👎)")


class FeedbackStats(BaseModel):
    total_events: int = 0
    by_recommendation: list[RecoStat] = Field(default_factory=list)
    note: str = "피드백은 추천·설명 개선에만 사용하며, 진단 모델 재학습에 쓰지 않습니다."


# ── P5: 재진단 변화추적(F8) ──────────────────────────────────────
class CompareResponse(BaseModel):
    comparable: bool
    message: str = ""
    changes: dict = Field(default_factory=dict, description="지표별 변화(이전→현재)")
