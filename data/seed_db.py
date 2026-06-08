"""화이트리스트 CSV → DB(Ingredient 표) 적재 스크립트.

실행(backend 폴더의 venv 사용 권장):
    cd "C:\\kaist LBC project"
    backend\\.venv\\Scripts\\python.exe data\\seed_db.py

같은 성분(name)이 이미 있으면 갱신하고, 없으면 새로 넣는다(중복 방지).
"""
import csv
import sys
from pathlib import Path

# backend 패키지를 import 할 수 있도록 경로 추가
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.database import SessionLocal, init_db  # noqa: E402
from app.models import Ingredient  # noqa: E402

CSV_PATH = Path(__file__).resolve().parent / "whitelist_cosmetic.csv"


def _split(raw: str) -> list[str]:
    """';'로 구분된 문자열을 리스트로(빈 항목 제거)."""
    return [x.strip() for x in (raw or "").split(";") if x.strip()]


def seed() -> int:
    init_db()
    db = SessionLocal()
    count = 0
    try:
        with CSV_PATH.open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                name = row["name"].strip()
                existing = (
                    db.query(Ingredient).filter(Ingredient.name == name).first()
                )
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
        db.commit()
    finally:
        db.close()
    return count


if __name__ == "__main__":
    n = seed()
    print(f"성분 {n}개를 DB에 적재했습니다. (CSV: {CSV_PATH.name})")
