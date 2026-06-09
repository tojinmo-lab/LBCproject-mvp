import { useState } from "react";
import { generateReport, logFeedback } from "../api";
import type { RecommendationItem, RecommendationList, ReportResponse } from "../types";
import { PhoneFrame, Tag } from "../ui";

// 예시 제품(외부 구매 검색 링크). MVP는 자체 커머스를 만들지 않으므로
// 실제 구매는 외부 쇼핑 검색으로 연결한다.
function sampleProducts(name: string) {
  const q = encodeURIComponent(name);
  return [
    { mall: "올리브영", title: `${name} 데일리 세럼 30ml`, price: "19,900원",
      url: `https://www.oliveyoung.co.kr/store/search/getSearchMain.do?query=${q}` },
    { mall: "쿠팡", title: `${name} 집중 앰플 50ml`, price: "24,500원",
      url: `https://www.coupang.com/np/search?q=${q}` },
    { mall: "네이버쇼핑", title: `${name} 함유 수분크림`, price: "15,000원",
      url: `https://search.shopping.naver.com/search/all?query=${q}` },
  ];
}

// 한 성분 카드: 상층(5블록 설명) + 하층(기본 정보)
function IngredientCard({ item }: { item: RecommendationItem }) {
  const [open, setOpen] = useState(false);
  const [report, setReport] = useState<ReportResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [showProd, setShowProd] = useState(false);
  const isReco = item.type === "추천";

  const [sat, setSat] = useState<string>("");

  async function toggle() {
    const next = !open;
    setOpen(next);
    if (next) logFeedback("조회", item.id); // 성분 상세 조회 기록
    if (next && !report) {
      setLoading(true);
      try {
        setReport(await generateReport(item.id));
      } catch {
        /* noop */
      } finally {
        setLoading(false);
      }
    }
  }

  function rate(up: boolean) {
    setSat(up ? "up" : "down");
    logFeedback("만족도", item.id, { rating: up ? "up" : "down" });
  }

  return (
    <div className="card">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <span>
          <Tag kind={isReco ? "reco" : "ref"}>{item.type}</Tag>{" "}
          <Tag kind="info">{item.target_indicator}</Tag>{" "}
          <b>{item.ingredient.name}</b>
        </span>
        <button className="btn--link" onClick={toggle}>
          {open ? "접기" : "왜 필요한가 ▾"}
        </button>
      </div>
      {!isReco && (
        <p className="muted" style={{ margin: "6px 0 0" }}>
          근거가 제한적인 참고 성분입니다. 효능을 단정하지 않습니다.
        </p>
      )}

      {open && (
        <div style={{ marginTop: 8 }}>
          {loading && <p className="muted">설명을 불러오는 중…</p>}
          {report && (
            <>
              {/* 상층: 5블록 설명 */}
              <div className="block"><div className="block__h">① 진단 연결</div>{report.report.block1_diagnosis_link}</div>
              <div className="block"><div className="block__h">② 효능</div>{report.report.block2_efficacy}</div>
              <div className="block"><div className="block__h">③ 원리(모식도)</div>{report.report.block3_mechanism}</div>
              <div className="block">
                <div className="block__h">④ 근거 (화이트리스트 출처)</div>
                <div className="evidence">
                  <ul style={{ margin: 0, paddingLeft: 16 }}>
                    {report.report.block4_evidence.citations.map((c, i) => (
                      <li key={i}>{c}</li>
                    ))}
                  </ul>
                  <span className="muted">{report.report.block4_evidence.note}</span>
                </div>
              </div>
              <div className="block"><div className="block__h">⑤ 사용 맥락</div>{report.report.block5_usage}</div>

              {/* 하층: 기본 정보 */}
              <div className="card card--soft" style={{ marginTop: 8 }}>
                <div className="block__h">기본 정보</div>
                <p style={{ margin: 0 }} className="muted">
                  전성분(INCI): {item.ingredient.inci || "-"}<br />
                  근거 등급: {item.ingredient.evidence_tier} · 함량: 제품별 상이
                </p>
              </div>
              {isReco && (
                <>
                  <button
                    className="btn"
                    onClick={() => {
                      if (!showProd) logFeedback("클릭", item.id); // 제품 보기 클릭
                      setShowProd(!showProd);
                    }}
                  >
                    {showProd ? "제품 닫기" : "제품 보기 →"}
                  </button>
                  {showProd && (
                    <div style={{ marginTop: 8 }}>
                      <p className="muted">예시 제품 (외부 쇼핑몰 구매 링크)</p>
                      {sampleProducts(item.ingredient.name).map((p) => (
                        <div key={p.mall} className="card" style={{ marginBottom: 8 }}>
                          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                            <div>
                              <span className="tag tag--info">{p.mall}</span>
                              <div style={{ fontWeight: 700, marginTop: 4 }}>{p.title}</div>
                              <div className="muted">{p.price}</div>
                            </div>
                            <a className="btn btn--ghost" style={{ width: "auto", padding: "8px 12px", textDecoration: "none" }}
                               href={p.url} target="_blank" rel="noreferrer"
                               onClick={() => logFeedback("구매", item.id, { mall: p.mall })}>
                              구매하기 ↗
                            </a>
                          </div>
                        </div>
                      ))}
                      <p className="muted">* 예시이며, 실제 구매는 외부 쇼핑몰에서 이뤄집니다.</p>
                    </div>
                  )}
                </>
              )}

              {/* 만족도 수집(👍/👎) → FeedbackEvent(만족도) */}
              <div className="card card--soft" style={{ marginTop: 8 }}>
                <span style={{ fontSize: 13 }}>이 추천이 도움이 됐나요?</span>{" "}
                <button className="btn--link" style={{ fontSize: 18 }}
                        onClick={() => rate(true)}>{sat === "up" ? "👍✓" : "👍"}</button>
                <button className="btn--link" style={{ fontSize: 18 }}
                        onClick={() => rate(false)}>{sat === "down" ? "👎✓" : "👎"}</button>
                {sat && <span className="muted"> 피드백 감사합니다!</span>}
              </div>
            </>
          )}
        </div>
      )}
    </div>
  );
}

export function S006Detail({
  category,
  recommendations,
  onBack,
}: {
  category: string;
  recommendations: RecommendationList;
  onBack: () => void;
}) {
  // 시술 = 추천하지 않고 중립 정보만
  if (category === "시술") {
    return (
      <PhoneFrame title={`${category} · 정보 제공`}>
        <button className="btn--link" onClick={onBack}>‹ 솔루션 허브</button>
        <h2 className="screen-title">{category} <Tag kind="info">정보 제공</Tag></h2>
        <div className="card card--soft">
          <p>시술 카테고리는 <b>추천하지 않고 중립 정보만</b> 제공합니다.
            <br />시술 종류·일반적 고려사항 등 객관적 정보를 안내하며,
            특정 업체나 제품을 권하지 않습니다.</p>
        </div>
        <p className="muted">의료 행위 관련 결정은 전문의와 상담하세요.</p>
      </PhoneFrame>
    );
  }

  const inCat = (arr: RecommendationItem[]) =>
    arr.filter((i) => i.ingredient.category === category);
  const reco = inCat(recommendations.recommended);
  const ref = inCat(recommendations.reference);
  const isCosmetic = category === "화장품";

  return (
    <PhoneFrame title={category}>
      <button className="btn--link" onClick={onBack}>‹ 솔루션 허브</button>
      <h2 className="screen-title">
        {category} 솔루션 {!isCosmetic && <span className="muted">(샘플)</span>}
      </h2>
      {!isCosmetic && (
        <p className="muted">* 이 카테고리는 동일 틀의 <b>샘플</b>입니다(화장품만 콘텐츠 충실).</p>
      )}

      {reco.length === 0 && ref.length === 0 && (
        <div className="card card--soft">표시할 성분이 없습니다.</div>
      )}

      {reco.length > 0 && <div className="section-label">추천 성분 (근거 있음)</div>}
      {reco.map((item) => <IngredientCard key={item.id} item={item} />)}

      {ref.length > 0 && <div className="section-label">참고 성분 (근거 제한적)</div>}
      {ref.map((item) => <IngredientCard key={item.id} item={item} />)}
    </PhoneFrame>
  );
}
