import { Character, GradeBar, PhoneFrame } from "../ui";
import type { DiagnosisResult } from "../types";

// S-004 1단계 공익 리포트
// ⚠️ 제약: 제품을 넣지 않는다 — 진단 결과 + 원인(XAI) + 행동 솔루션(무료)만.
export function S004Report1({
  diagnosis,
  concerns,
  bridge,
  stage1,
  context,
  onNext,
}: {
  diagnosis: DiagnosisResult;
  concerns: string[];
  bridge: string;
  stage1: Record<string, string>;
  context: Record<string, string>;
  onNext: () => void;
}) {
  const focus = concerns.slice(0, 2).join(", ") || "피부";

  // 원인 후보를 '설문 답변 기반'으로 구성 (설문과 모순되지 않게)
  const causes: string[] = [];
  if (["많음", "높음"].includes(context["햇빛노출"])) causes.push("잦은 자외선 노출");
  if (stage1["피부타입"] === "건성") causes.push("건성 경향");
  if (stage1["피부타입"] === "지성") causes.push("지성 경향");
  if (context["수면"] === "6시간 미만") causes.push("수면 부족");
  if (causes.length === 0) causes.push("생활습관·환경 요인");

  return (
    <PhoneFrame title="내 피부 리포트">
      <div className="card card--soft center">
        <Character clarity={1} size={92} />
        <div className="muted">분석 완료 — 캐릭터가 선명해졌어요!</div>
      </div>
      <h2 className="screen-title">진단 결과 (추정)</h2>

      <div className="card">
        {Object.entries(diagnosis.scores_display).map(([name, disp]) => (
          <GradeBar key={name} name={name} display={disp} />
        ))}
        <p className="muted">* 촬영 조건에 따른 추정값이며, 신뢰도와 함께 제공됩니다.</p>
      </div>

      <h3>왜 이럴까요? (원인)</h3>
      <div className="card card--soft">
        <p><b>{causes.join(" · ")}</b> 등이 <b>{focus}</b>에 영향을 줄 수 있습니다.
          <br /><span className="muted">* 설문 답변을 바탕으로 한 추정이며, 기여도 시각화는 추후 제공</span></p>
      </div>

      <h3>지금 할 수 있는 것 (무료 · 제품 없음)</h3>
      <div className="card card--soft">
        <p>· 외출 시 자외선 차단 습관 들이기<br />
           · 충분한 수면과 수분 섭취<br />
           · 과도한 각질 제거 피하기</p>
      </div>

      <div className="divider" />

      {/* 납득의 다리 (F4 생성 카피) */}
      <div className="card" style={{ borderColor: "#2f6df0" }}>
        <p style={{ margin: 0 }}>{bridge || "습관만으로는 한계가 있을 수 있어요."}</p>
      </div>
      <button className="btn" onClick={onNext}>맞춤 솔루션 보기 →</button>
    </PhoneFrame>
  );
}
