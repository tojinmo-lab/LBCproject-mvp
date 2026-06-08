"""애플리케이션 설정값 모음.

여기 모아두면 DB 경로·진단 기준값 같은 설정을 한 곳에서 관리할 수 있다.
"""
from pathlib import Path

# backend/ 폴더 기준 경로
BACKEND_DIR = Path(__file__).resolve().parent.parent

# SQLite 파일 경로 (backend/lbc.db 하나로 동작 — 외부 DB 서버 불필요)
DATABASE_URL = f"sqlite:///{BACKEND_DIR / 'lbc.db'}"

# 진단 5개 지표 (PRD F1)
DIAGNOSIS_INDICATORS = ["색소", "주름", "탄력", "수분", "모공"]

# 이미지 품질 Q 임계값 (0.0~1.0)
# - 이 값 미만이면서 얼굴 미검출/심한 흐림일 때만 '재촬영' 안내.
#   그 외에는 진행하고 신뢰도만 표시한다. (설계 제약 1)
QUALITY_RECAPTURE_THRESHOLD = 0.25
