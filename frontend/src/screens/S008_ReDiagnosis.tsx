import { useEffect, useState } from "react";
import { compareDiagnosis } from "../api";
import { Character, PhoneFrame } from "../ui";

// S-008 재진단 변화 리포트 (조건부)
export function S008ReDiagnosis({
  current,
  previous,
  onBack,
}: {
  current: string;
  previous: string;
  onBack: () => void;
}) {
  const [res, setRes] = useState<any>(null);

  useEffect(() => {
    compareDiagnosis(current, previous).then(setRes).catch(() => setRes({ comparable: false, message: "비교를 불러올 수 없습니다." }));
  }, [current, previous]);

  return (
    <PhoneFrame title="재진단 결과">
      <button className="btn--link" onClick={onBack}>‹ 마이페이지</button>
      <div className="card card--soft center">
        <Character clarity={1} size={88} />
        <div className="muted">실천 보상 — 캐릭터가 더 환해졌어요!</div>
      </div>
      <h2 className="screen-title">지난 진단 대비 변화</h2>

      {!res && <p className="muted">불러오는 중…</p>}

      {res && !res.comparable && (
        <div className="card card--soft">
          <p>{res.message}</p>
          <span className="muted">* 촬영 조건이 다르면 변화 비교를 생략하고 현재 상태만 보여드립니다.</span>
        </div>
      )}

      {res && res.comparable && (
        <div className="card">
          {Object.entries(res.changes).map(([ind, c]: any) => (
            <div key={ind} style={{ display: "flex", justifyContent: "space-between", padding: "6px 0", borderBottom: "1px solid #eef0f3" }}>
              <span><b>{ind}</b></span>
              <span>
                {c.before} → {c.after}{" "}
                <b style={{ color: c.direction === "개선" ? "#1f8a4c" : c.direction === "악화" ? "#e6553b" : "#6b7280" }}>
                  {c.direction === "개선" ? "↓ 개선" : c.direction === "악화" ? "↑ 악화" : "· 유지"}
                </b>
              </span>
            </div>
          ))}
          <p className="muted" style={{ marginTop: 8 }}>{res.message}</p>
        </div>
      )}
    </PhoneFrame>
  );
}
