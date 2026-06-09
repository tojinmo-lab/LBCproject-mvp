"""LBC 백엔드 서버 시작점.

실행:  uvicorn app.main:app --reload   (backend/ 폴더에서)
문서:  http://localhost:8000/docs       (버튼으로 직접 테스트 가능)
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db
from app.routers import (
    compare,
    diagnosis,
    feedback,
    listings,
    recommendation,
    reports,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """서버가 켜질 때 DB 표를 준비하고(없으면 생성), 비어 있으면 자동 적재한다."""
    init_db()
    from app.database import SessionLocal
    from app.services.seed import auto_seed

    db = SessionLocal()
    try:
        auto_seed(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="LBC API",
    description="AI 피부·노화 진단 기반 개인화 솔루션 — P1(진단 입력)",
    version="0.1.0",
    lifespan=lifespan,
)

# 프론트엔드(Vite 개발 서버 등)에서 호출할 수 있도록 CORS 허용 (로컬 데모용)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # MVP/키오스크 로컬 데모 — 모든 출처 허용
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["system"])
def health() -> dict:
    """서버가 살아있는지 확인하는 간단한 엔드포인트."""
    return {"status": "ok", "service": "LBC API", "phase": "P1"}


# 재진단 비교 라우터 — /diagnosis/{id}보다 먼저 등록(경로 충돌 방지)
app.include_router(compare.router)
# 진단 라우터 연결 (POST/GET /diagnosis)
app.include_router(diagnosis.router)
# 추천 라우터 연결 (POST/GET /recommendations)
app.include_router(recommendation.router)
# 설득 리포트 라우터 연결 (POST /reports/generate)
app.include_router(reports.router)
# 광고 라우터 연결 (GET /listings) — 추천과 분리
app.include_router(listings.router)
# 피드백 라우터 연결 (POST /feedback, GET /feedback/stats)
app.include_router(feedback.router)
