"""DB 모델(표) 모음.

P1: User / Diagnosis / SurveyResponse / EnvFactor
P2: Ingredient / Recommendation 추가
P4: AdListing 추가 (광고 영역 — 추천과 물리 분리)
P5: FeedbackEvent 추가 (피드백 로그 — 추천만 참조)
"""
from app.models.ad_listing import AdListing
from app.models.diagnosis import Diagnosis
from app.models.env_factor import EnvFactor
from app.models.feedback import FeedbackEvent
from app.models.ingredient import Ingredient
from app.models.recommendation import Recommendation
from app.models.survey import SurveyResponse
from app.models.user import User

__all__ = [
    "User",
    "Diagnosis",
    "SurveyResponse",
    "EnvFactor",
    "Ingredient",
    "Recommendation",
    "AdListing",
    "FeedbackEvent",
]
