"""샘플 데이터(CSV) → DB 적재 스크립트.

실행(backend 폴더의 venv 사용 권장):
    cd "C:\\kaist LBC project"
    backend\\.venv\\Scripts\\python.exe data\\seed_db.py

적재 대상:
  - 성분(Ingredient): 화장품(충실) + 화장품 외 카테고리 샘플
  - 광고(AdListing): 운동·웰니스·에스테틱·병원(월정액만) — 추천과 분리
같은 이름이 이미 있으면 갱신, 없으면 새로 넣는다(중복 방지).
"""
import csv
import sys
from pathlib import Path

# backend 패키지를 import 할 수 있도록 경로 추가
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.database import SessionLocal, init_db  # noqa: E402
from app.models import AdListing, Ingredient  # noqa: E402
from app.models.ad_listing import assert_billing_allowed  # noqa: E402

DATA_DIR = Path(__file__).resolve().parent
INGREDIENT_CSVS = ["whitelist_cosmetic.csv", "whitelist_samples.csv"]
AD_CSV = "ad_listings.csv"


def _split(raw: str) -> list[str]:
    return [x.strip() for x in (raw or "").split(";") if x.strip()]


def _seed_ingredients(db) -> int:
    count = 0
    for fname in INGREDIENT_CSVS:
        path = DATA_DIR / fname
        if not path.exists():
            continue
        with path.open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                name = row["name"].strip()
                existing = db.query(Ingredient).filter(Ingredient.name == name).first()
                target = existing or Ingredient(name=name)
                target.inci = row["inci"].strip()
                target.category = row["category"].strip()
                target.targets = _split(row["targets"])
                target.evidence_tier = row["evidence_tier"].strip().upper()
                target.is_whitelisted = row["is_whitelisted"].strip().lower() == "true"
                target.source_refs = _split(row["source_refs"])
                target.note = row.get("note", "").strip()
                if existing is None:
                    db.add(target)
                count += 1
    return count


def _seed_ads(db) -> int:
    path = DATA_DIR / AD_CSV
    if not path.exists():
        return 0
    count = 0
    with path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            partner = row["partner_name"].strip()
            category = row["category"].strip()
            billing = row["billing_type"].strip()
            # 병원 정률 과금 차단(의료법) — 위반이면 저장하지 않고 건너뜀
            try:
                assert_billing_allowed(category, billing)
            except ValueError as e:
                print(f"  [차단] {partner} ({category}/{billing}) — {e}")
                continue
            existing = (
                db.query(AdListing).filter(AdListing.partner_name == partner).first()
            )
            ad = existing or AdListing(partner_name=partner)
            ad.category = category
            ad.billing_type = billing
            ad.content = {"title": row.get("title", ""), "description": row.get("description", "")}
            ad.is_ad = True
            if existing is None:
                db.add(ad)
            count += 1
    return count


def seed() -> tuple[int, int]:
    init_db()
    db = SessionLocal()
    try:
        n_ing = _seed_ingredients(db)
        n_ad = _seed_ads(db)
        db.commit()
    finally:
        db.close()
    return n_ing, n_ad


if __name__ == "__main__":
    n_ing, n_ad = seed()
    print(f"성분 {n_ing}개, 광고 {n_ad}개를 DB에 적재했습니다.")
