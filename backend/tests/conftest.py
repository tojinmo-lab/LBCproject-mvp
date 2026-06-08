"""테스트 공통 준비물.

- client: 임시 DB(테스트 전용)에 연결된 API 테스트 클라이언트
- make_good_image / make_bad_image: 테스트용 샘플 이미지 생성
  (실제 사진 파일을 저장소에 올리지 않고, 그때그때 만들어 쓴다)
"""
import io
import random

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import models  # noqa: F401  (모델 등록)
from app.database import Base, get_db
from app.main import app


@pytest.fixture
def client(tmp_path):
    """매 테스트마다 깨끗한 임시 DB를 쓰는 API 클라이언트."""
    db_file = tmp_path / "test.db"
    engine = create_engine(
        f"sqlite:///{db_file}", connect_args={"check_same_thread": False}
    )
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def make_good_image() -> bytes:
    """분석에 충분한 '양호한' 샘플 이미지(또렷·적정 밝기·충분한 해상도)."""
    rng = random.Random(42)  # 고정 시드 → 항상 같은 이미지
    img = Image.new("RGB", (300, 300))
    pixels = [
        (
            rng.randint(80, 180),
            rng.randint(80, 180),
            rng.randint(80, 180),
        )
        for _ in range(300 * 300)
    ]
    img.putdata(pixels)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    return buf.getvalue()


def make_bad_image() -> bytes:
    """극저품질 샘플(너무 작고 거의 균일) → 재촬영 안내 대상."""
    img = Image.new("RGB", (24, 24), color=(127, 127, 127))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()
