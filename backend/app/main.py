"""LBC 백엔드 서버 시작점.

실행:  uvicorn app.main:app --reload   (backend/ 폴더에서)
문서:  http://localhost:8000/docs       (버튼으로 직접 테스트 가능)
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import init_db
from app.routers import diagnosis, recommendation, reports


@asynccontextmanager
async def lifespan(app: FastAPI):
    """서버가 켜질 때 DB 표를 준비한다(없으면 생성)."""
    init_db()
    yield


app = FastAPI(
    title="LBC API",
    description="AI 피부·노화 진단 기반 개인화 솔루션 — P1(진단 입력)",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health", tags=["system"])
def health() -> dict:
    """서버가 살아있는지 확인하는 간단한 엔드포인트."""
    return {"status": "ok", "service": "LBC API", "phase": "P1"}


# 진단 라우터 연결 (POST/GET /diagnosis)
app.include_router(diagnosis.router)
# 추천 라우터 연결 (POST/GET /recommendations)
app.include_router(recommendation.router)
# 설득 리포트 라우터 연결 (POST /reports/generate)
app.include_router(reports.router)
