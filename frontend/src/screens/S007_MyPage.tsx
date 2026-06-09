import { useState } from "react";
import { getFeedbackStats, logFeedback } from "../api";
import type { DiagnosisResult } from "../types";
import { PhoneFrame } from "../ui";

const MISSIONS = ["자외선 차단제 바르기", "물 1L 마시기", "8시간 수면"];

export function S007MyPage({
  diagnosis,
  hasPrev,
  onRestart,
  onCompare,
  onBack,
}: {
  diagnosis: DiagnosisResult;
  hasPrev: boolean;
  onRestart: () => void;
  onCompare: () => void;
  onBack: () => void;
}) {
  const [done, setDone] = useState<Record<string, boolean>>({});
  const [stats, setStats] = useState<any>(null);

  function toggleMission(m: string) {
    const next = { ...done, [m]: !done[m] };
    setDone(next);
    if (next[m]) logFeedback("미션완료", null, { mission: m }); // 미션완료 기록
  }

  async function loadStats() {
    try {
      setStats(await getFeedbackStats());
    } catch {
      setStats({ error: true });
    }
  }

  return (
    <PhoneFrame title="마이페이지">
      <button className="btn--link" onClick={onBack}>‹ 솔루션 허브</button>
      <h2 className="screen-title">마이</h2>

      <h3>오늘의 미션 (무료)</h3>
      <div className="card card--soft">
        {MISSIONS.map((m) => (
          <label key={m} className="check">
            <input type="checkbox" checked={!!done[m]} onChange={() => toggleMission(m)} />
            <span>{m}</span>
          </label>
        ))}
        <span className="muted">체크하면 '미션완료'로 기록돼요.</span>
      </div>

      <h3>내 진단 이력</h3>
      <div className="card">
        {Object.entries(diagnosis.scores_display).map(([k, v]) => (
          <div key={k} style={{ fontSize: 13 }}>{k}: {v}</div>
        ))}
      </div>

      <button className="btn" onClick={onRestart}>다시 진단하기 (재진단) →</button>
      {hasPrev && (
        <button className="btn btn--ghost" onClick={onCompare}>지난 진단과 변화 보기</button>
      )}

      <h3>기초 적중도 집계 (팀 확인용)</h3>
      <button className="btn btn--ghost" onClick={loadStats}>집계 불러오기</button>
      {stats && !stats.error && (
        <div className="card card--soft" style={{ marginTop: 8 }}>
          <div className="muted">총 이벤트 {stats.total_events}건</div>
          {stats.by_recommendation.length === 0 && <p className="muted">아직 집계할 행동이 없습니다.</p>}
          {stats.by_recommendation.map((r: any, i: number) => (
            <div key={i} style={{ fontSize: 12, borderTop: "1px solid #e5e8ee", padding: "6px 0" }}>
              <b>[{r.indicator}] {r.ingredient}</b><br />
              조회 {r.views} · 클릭 {r.clicks} · 구매 {r.purchases} ·
              채택률 {(r.adoption_rate * 100).toFixed(0)}% ·
              만족도 {(r.satisfaction_rate * 100).toFixed(0)}%
            </div>
          ))}
          <p className="muted" style={{ marginTop: 6 }}>{stats.note}</p>
        </div>
      )}
    </PhoneFrame>
  );
}
