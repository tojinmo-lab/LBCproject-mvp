"""DB가 비어 있으면 자동 적재(배포·최초 실행 편의).

- 로컬: data\\*.csv 가 있으면 그걸로 적재.
- 배포(파일이 없을 때): 코드에 내장된 기본 데이터로 적재 → 어디서나 동작.
설계 제약: 병원 광고는 월정액만(정률 저장 거부).
"""
import csv

from app.config import BACKEND_DIR
from app.models import AdListing, Ingredient
from app.models.ad_listing import assert_billing_allowed

DATA_DIR = BACKEND_DIR.parent / "data"
INGREDIENT_CSVS = ("whitelist_cosmetic.csv", "whitelist_samples.csv")

# 파일이 없을 때 사용할 내장 기본 데이터 (CSV와 동일 내용)
# (name, inci, category, targets, tier, whitelisted, source_refs)
_FALLBACK_INGREDIENTS = [
    ("나이아신아마이드", "Niacinamide", "화장품", ["색소", "수분", "모공"], "A", True, ["식약처 기능성화장품 고시(미백)", "CIR Final Report"]),
    ("알부틴", "Arbutin", "화장품", ["색소"], "A", True, ["식약처 기능성화장품 고시(미백)"]),
    ("비타민C(아스코르빈산)", "Ascorbic Acid", "화장품", ["색소"], "B", True, ["CIR Final Report", "PubMed 리뷰"]),
    ("레티놀", "Retinol", "화장품", ["주름", "탄력"], "A", True, ["식약처 기능성화장품 고시(주름개선)", "CIR Final Report"]),
    ("아데노신", "Adenosine", "화장품", ["주름"], "A", True, ["식약처 기능성화장품 고시(주름개선)"]),
    ("팔미토일펜타펩타이드", "Palmitoyl Pentapeptide-4", "화장품", ["탄력", "주름"], "B", True, ["CIR Final Report"]),
    ("히알루론산", "Sodium Hyaluronate", "화장품", ["수분"], "A", True, ["식약처 화장품 원료 기준", "CIR Final Report"]),
    ("판테놀", "Panthenol", "화장품", ["수분"], "B", True, ["CIR Final Report"]),
    ("세라마이드", "Ceramide NP", "화장품", ["수분"], "B", True, ["CIR Final Report"]),
    ("글리세린", "Glycerin", "화장품", ["수분"], "A", True, ["식약처 화장품 원료 기준", "CIR Final Report"]),
    ("알파-비사보롤", "Bisabolol", "화장품", ["색소"], "B", True, ["CIR Final Report"]),
    ("감초추출물", "Glycyrrhiza Glabra Root Extract", "화장품", ["색소"], "C", False, ["일부 학술 문헌(근거 제한적)"]),
    ("알로에베라추출물", "Aloe Barbadensis Leaf Extract", "화장품", ["수분"], "C", False, ["일부 학술 문헌(근거 제한적)"]),
    ("비타민C(건기식)", "Ascorbic Acid", "건강기능식품", ["색소"], "B", True, ["식약처 건강기능식품 기능성원료 고시"]),
    ("저분자콜라겐펩타이드", "Collagen Peptide", "건강기능식품", ["탄력", "수분"], "B", True, ["식약처 건강기능식품 기능성원료 고시"]),
    ("LED마스크", "LED Device", "뷰티디바이스", ["주름", "탄력"], "C", False, ["제조사 제공 자료(근거 제한적)"]),
    ("갈바닉기기", "Galvanic Device", "뷰티디바이스", ["탄력"], "C", False, ["제조사 제공 자료(근거 제한적)"]),
]

# (partner, category, billing, title, desc)
_FALLBACK_ADS = [
    ("더핏 웰니스짐", "운동·웰니스", "월정액", "피부에 좋은 유산소 클래스", "주 3회 그룹 운동 (광고)"),
    ("글로우 에스테틱", "에스테틱", "월정액", "수분 집중 관리 프로그램", "피부 결 케어 (광고)"),
    ("한빛 피부과의원", "병원", "월정액", "피부 상담 안내", "전문의 상담 (광고 · 월정액)"),
]


def _split(raw: str) -> list[str]:
    return [x.strip() for x in (raw or "").split(";") if x.strip()]


def _add_ingredient(db, name, inci, category, targets, tier, wl, refs, note=""):
    db.add(Ingredient(
        name=name, inci=inci, category=category, targets=targets,
        evidence_tier=tier, is_whitelisted=wl, source_refs=refs, note=note,
    ))


def _add_ad(db, partner, category, billing, title, desc):
    try:
        assert_billing_allowed(category, billing)  # 병원 정률 차단
    except ValueError:
        return
    db.add(AdListing(
        partner_name=partner, category=category, billing_type=billing, is_ad=True,
        content={"title": title, "description": desc},
    ))


def auto_seed(db) -> None:
    if db.query(Ingredient).first() is not None:
        return  # 이미 데이터 있음

    csv_found = any((DATA_DIR / f).exists() for f in INGREDIENT_CSVS)
    try:
        if csv_found:
            # 로컬: CSV로 적재
            for fname in INGREDIENT_CSVS:
                path = DATA_DIR / fname
                if not path.exists():
                    continue
                with path.open(encoding="utf-8") as f:
                    for row in csv.DictReader(f):
                        _add_ingredient(
                            db, row["name"].strip(), row["inci"].strip(),
                            row["category"].strip(), _split(row["targets"]),
                            row["evidence_tier"].strip().upper(),
                            row["is_whitelisted"].strip().lower() == "true",
                            _split(row["source_refs"]), row.get("note", "").strip(),
                        )
            ad_path = DATA_DIR / "ad_listings.csv"
            if ad_path.exists():
                with ad_path.open(encoding="utf-8") as f:
                    for row in csv.DictReader(f):
                        _add_ad(db, row["partner_name"].strip(), row["category"].strip(),
                                row["billing_type"].strip(), row.get("title", ""), row.get("description", ""))
        else:
            # 배포: 내장 데이터로 적재
            for ing in _FALLBACK_INGREDIENTS:
                _add_ingredient(db, *ing)
            for ad in _FALLBACK_ADS:
                _add_ad(db, *ad)
        db.commit()
    except Exception:
        db.rollback()
