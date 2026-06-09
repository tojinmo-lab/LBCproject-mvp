"""테스트 공통 준비물.

- client: 임시 DB(테스트 전용)에 연결된 API 테스트 클라이언트
- seeded_client: 위 client + 화이트리스트 성분이 미리 적재된 상태(P2 추천 테스트용)
- make_good_image / make_bad_image: 테스트용 샘플 이미지 생성
"""
import csv
import io
import random
from contextlib import contextmanager
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import models  # noqa: F401  (모델 등록)
from app.database import Base, get_db
from app.main import app
from app.models import Ingredient

CSV_PATH = (
    Path(__file__).resolve().parent.parent.parent / "data" / "whitelist_cosmetic.csv"
)


def _split(raw: str) -> list[str]:
    return [x.strip() for x in (raw or "").split(";") if x.strip()]


def _seed_ingredients(session) -> None:
    """화이트리스트 CSV를 테스트 DB에 적재한다."""
    with CSV_PATH.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            session.add(
                Ingredient(
                    name=row["name"].strip(),
                    inci=row["inci"].strip(),
                    category=row["category"].strip(),
                    targets=_split(row["targets"]),
                    evidence_tier=row["evidence_tier"].strip().upper(),
                    is_whitelisted=row["is_whitelisted"].strip().lower() == "true",
                    source_refs=_split(row["source_refs"]),
                    note=row.get("note", "").strip(),
                )
            )
    session.commit()


def _seed_ads(session) -> None:
    """광고(AdListing) 샘플을 테스트 DB에 적재한다(P4 — 병원은 월정액만)."""
    from app.models import AdListing

    ads = [
        AdListing(partner_name="더핏 웰니스짐", category="운동·웰니스",
                  billing_type="월정액", content={"title": "운동 클래스"}),
        AdListing(partner_name="글로우 에스테틱", category="에스테틱",
                  billing_type="월정액", content={"title": "수분 관리"}),
        AdListing(partner_name="한빛 피부과", category="병원",
                  billing_type="월정액", content={"title": "상담 안내"}),
    ]
    session.add_all(ads)
    session.commit()


@contextmanager
def _build_client(tmp_path, seed: bool, seed_ads: bool = False):
    db_file = tmp_path / "test.db"
    engine = create_engine(
        f"sqlite:///{db_file}", connect_args={"check_same_thread": False}
    )
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    if seed or seed_ads:
        s = TestingSession()
        try:
            if seed:
                _seed_ingredients(s)
            if seed_ads:
                _seed_ads(s)
        finally:
            s.close()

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


@pytest.fixture
def client(tmp_path):
    """깨끗한 임시 DB 클라이언트(성분 미적재)."""
    with _build_client(tmp_path, seed=False) as c:
        yield c


@pytest.fixture
def seeded_client(tmp_path):
    """화이트리스트 성분이 적재된 임시 DB 클라이언트(추천 테스트용)."""
    with _build_client(tmp_path, seed=True) as c:
        yield c


@pytest.fixture
def client_with_ads(tmp_path):
    """성분 + 광고가 적재된 클라이언트(P4 광고 분리 테스트용)."""
    with _build_client(tmp_path, seed=True, seed_ads=True) as c:
        yield c


@pytest.fixture
def seeded_session(tmp_path):
    """화이트리스트 성분이 적재된 DB 세션(추천 엔진 단위 테스트용)."""
    engine = create_engine(
        f"sqlite:///{tmp_path / 'unit.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    s = Session()
    _seed_ingredients(s)
    try:
        yield s
    finally:
        s.close()


def make_good_image() -> bytes:
    """분석에 충분한 '양호한' 샘플 이미지(또렷·적정 밝기·충분한 해상도)."""
    rng = random.Random(42)  # 고정 시드 → 항상 같은 이미지
    img = Image.new("RGB", (300, 300))
    pixels = [
        (rng.randint(80, 180), rng.randint(80, 180), rng.randint(80, 180))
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
