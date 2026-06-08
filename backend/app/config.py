"""애플리케이션 설정값 모음.

여기 모아두면 DB 경로·진단 기준값 같은 설정을 한 곳에서 관리할 수 있다.
"""
import os
from pathlib import Path

# backend/ 폴더 기준 경로
BACKEND_DIR = Path(__file__).resolve().parent.parent

# .env 파일(있으면) 로드 — API 키를 코드가 아닌 .env 에 둔다.
try:
    from dotenv import load_dotenv

    load_dotenv(BACKEND_DIR / ".env")
except ImportError:  # python-dotenv 미설치 시에도 동작(환경변수 직접 사용)
    pass

# SQLite 파일 경로 (backend/lbc.db 하나로 동작 — 외부 DB 서버 불필요)
DATABASE_URL = f"sqlite:///{BACKEND_DIR / 'lbc.db'}"

# 진단 5개 지표 (PRD F1)
DIAGNOSIS_INDICATORS = ["색소", "주름", "탄력", "수분", "모공"]

# 이미지 품질 Q 임계값 (0.0~1.0)
# - 이 값 미만이면서 얼굴 미검출/심한 흐림일 때만 '재촬영' 안내.
#   그 외에는 진행하고 신뢰도만 표시한다. (설계 제약 1)
QUALITY_RECAPTURE_THRESHOLD = 0.25

# ── AI③ 설득 리포트(Claude API) 설정 (PRD F4) ──────────────────
# API 키는 .env 파일의 ANTHROPIC_API_KEY 로만 읽는다(코드에 직접 쓰지 않음).
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
# 작성/검토에 쓰는 모델 (claude-api 스킬 기준 최신 모델)
LLM_MODEL = os.getenv("LLM_MODEL", "claude-opus-4-8")
# 5블록 생성 응답 토큰 한도
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "2000"))
# LLM 월 호출 한도(비용 보호). 0이면 제한 없음.
LLM_MONTHLY_CALL_LIMIT = int(os.getenv("LLM_MONTHLY_CALL_LIMIT", "1000"))


def llm_available() -> bool:
    """실제 Claude API를 부를 수 있는지(키가 있는지)."""
    return bool(ANTHROPIC_API_KEY)
