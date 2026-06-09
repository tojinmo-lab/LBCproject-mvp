"""DB가 비어 있으면 CSV로 자동 적재(배포·최초 실행 편의).

로컬에서는 data\\seed_db.py를 직접 실행해도 되고,
서버 기동 시 비어 있으면 이 함수가 한 번 채운다.
"""
import csv

from app.config import BACKEND_DIR
from app.models import AdListing, Ingredient
from app.models.ad_listing import assert_billing_allowed

DATA_DIR = BACKEND_DIR.parent / "data"


def _split(raw: str) -> list[str]:
    return [x.strip() for x in (raw or "").split(";") if x.strip()]


def auto_seed(db) -> None:
    # 이미 데이터가 있으면 아무 것도 하지 않는다.
    if db.query(Ingredient).first() is not None:
        return
    try:
        for fname in ("whitelist_cosmetic.csv", "whitelist_samples.csv"):
            path = DATA_DIR / fname
            if not path.exists():
                continue
            with path.open(encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    db.add(Ingredient(
                        name=row["name"].strip(), inci=row["inci"].strip(),
                        category=row["category"].strip(), targets=_split(row["targets"]),
                        evidence_tier=row["evidence_tier"].strip().upper(),
                        is_whitelisted=row["is_whitelisted"].strip().lower() == "true",
                        source_refs=_split(row["source_refs"]), note=row.get("note", "").strip(),
                    ))
        ad_path = DATA_DIR / "ad_listings.csv"
        if ad_path.exists():
            with ad_path.open(encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    cat = row["category"].strip()
                    bil = row["billing_type"].strip()
                    try:
                        assert_billing_allowed(cat, bil)  # 병원 정률 차단
                    except ValueError:
                        continue
                    db.add(AdListing(
                        partner_name=row["partner_name"].strip(), category=cat,
                        billing_type=bil, is_ad=True,
                        content={"title": row.get("title", ""), "description": row.get("description", "")},
                    ))
        db.commit()
    except Exception:
        db.rollback()
