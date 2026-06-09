import { useEffect, useState } from "react";
import { getListings } from "../api";
import type { AdListing, RecommendationList } from "../types";
import { PhoneFrame, Tag } from "../ui";

// 진단 기반 추천 카테고리 / 광고 카테고리 / 정보 제공 카테고리
const RECO_CATEGORIES = ["화장품", "건강기능식품", "뷰티디바이스"];
const AD_CATEGORIES = ["운동·웰니스", "에스테틱"];
const INFO_CATEGORIES = ["시술"];

export function S005Hub({
  recommendations,
  onSelectCategory,
  onMyPage,
}: {
  recommendations: RecommendationList;
  onSelectCategory: (category: string) => void;
  onMyPage: () => void;
}) {
  const [ads, setAds] = useState<Record<string, AdListing[]>>({});

  // 광고 영역: 추천과 '별도 API'(GET /listings)로 가져온다.
  useEffect(() => {
    AD_CATEGORIES.forEach(async (c) => {
      try {
        const r = await getListings(c);
        setAds((prev) => ({ ...prev, [c]: r.listings }));
      } catch {
        setAds((prev) => ({ ...prev, [c]: [] }));
      }
    });
  }, []);

  const all = [...recommendations.recommended, ...recommendations.reference];
  function countIn(cat: string) {
    return all.filter((i) => i.ingredient.category === cat).length;
  }
  function relatedness(cat: string) {
    const n = countIn(cat);
    if (n >= 3) return "관련도 높음";
    if (n >= 1) return "관련도 보통";
    return "관련도 낮음";
  }

  const focus = recommendations.concern_indicators.slice(0, 2).join(" / ") || "피부";

  return (
    <PhoneFrame title="나의 맞춤 솔루션">
      <h2 className="screen-title">핵심 고민: {focus}</h2>

      {/* ── 추천 영역 (진단 기반) ── */}
      <div className="section-label">진단 기반 추천</div>
      {RECO_CATEGORIES.map((cat) => (
        <div key={cat} className="cat-row" onClick={() => onSelectCategory(cat)}>
          <span><b>{cat}</b></span>
          <span className="cat-row__rel">{relatedness(cat)} ›</span>
        </div>
      ))}

      <div className="divider" />

      {/* ── 광고 영역 (물리적으로 분리) ── */}
      <div className="section-label">주변 제휴 서비스 <Tag kind="ad">광고</Tag></div>
      <div className="ad-zone">
        {AD_CATEGORIES.map((cat) => (
          <div key={cat}>
            <div style={{ fontWeight: 700, fontSize: 14, margin: "6px 0" }}>{cat}</div>
            {(ads[cat] ?? []).map((ad) => (
              <div key={ad.id} className="card" style={{ marginBottom: 8 }}>
                <Tag kind="ad">광고</Tag>{" "}
                <b>{ad.partner_name}</b>
                <p className="muted" style={{ margin: "4px 0 0" }}>
                  {ad.content?.title} — {ad.content?.description}
                </p>
              </div>
            ))}
            {(ads[cat] ?? []).length === 0 && (
              <p className="muted">표시할 광고가 없습니다.</p>
            )}
          </div>
        ))}

        {/* 시술 = 추천하지 않고 정보 제공만 */}
        {INFO_CATEGORIES.map((cat) => (
          <div key={cat} className="cat-row cat-row--info" onClick={() => onSelectCategory(cat)}>
            <span><b>{cat}</b></span>
            <Tag kind="info">정보 제공</Tag>
          </div>
        ))}
      </div>
      <p className="muted">광고는 추천 순위에 영향을 주지 않습니다.</p>
      <button className="btn btn--ghost" onClick={onMyPage}>마이페이지 · 미션 ›</button>
    </PhoneFrame>
  );
}
