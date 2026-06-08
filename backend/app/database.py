"""SQLite 데이터베이스 연결·세션 관리.

- engine: 실제 DB 파일과 연결하는 통로
- SessionLocal: 요청마다 열고 닫는 작업 세션
- Base: 모든 DB 표(모델)가 상속하는 부모
- get_db: FastAPI가 요청마다 세션을 주입해주는 함수
"""
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import DATABASE_URL

# SQLite는 기본적으로 한 스레드만 허용 → FastAPI용으로 옵션 해제
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """모든 DB 모델의 부모 클래스."""


def get_db() -> Generator[Session, None, None]:
    """요청 1건마다 DB 세션을 열고, 끝나면 닫는다."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """정의된 모든 표(테이블)를 DB에 생성한다(없을 때만)."""
    # 모델을 import 해야 Base가 표 구조를 인식한다.
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
