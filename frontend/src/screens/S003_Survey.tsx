import { useState } from "react";
import { Character, Gauge, PhoneFrame } from "../ui";

// 4스테이지 게임형 설문 (PRD F2)
//  - Stage 1 「내 피부 알기」: 타입·민감도·기왕력 → 진단 해석 보정(stage1)
//  - Stage 2~4 생활/햇빛/케어 → 추천 맥락(stage2_4)
type Q = { key: string; q: string; opts: string[] };
type Stage = { title: string; group: "stage1" | "stage2_4"; questions: Q[] };

const STAGES: Stage[] = [
  {
    title: "내 피부 알기",
    group: "stage1",
    questions: [
      { key: "피부타입", q: "평소 피부 타입은?", opts: ["건성", "지성", "복합", "민감"] },
      { key: "민감도", q: "피부 민감도는?", opts: ["낮음", "보통", "높음"] },
      { key: "주요고민", q: "가장 신경 쓰이는 피부 고민은?", opts: ["색소", "주름", "탄력", "수분", "모공"] },
      { key: "기왕력", q: "겪어본 피부 트러블은?", opts: ["없음", "색소(기미·잡티)", "여드름", "홍조·민감"] },
    ],
  },
  {
    title: "생활",
    group: "stage2_4",
    questions: [
      { key: "수면", q: "평균 수면 시간은?", opts: ["6시간 미만", "6~8시간", "8시간 이상"] },
      { key: "수분섭취", q: "하루 물 섭취량은?", opts: ["적음", "보통", "많음"] },
    ],
  },
  {
    title: "햇빛",
    group: "stage2_4",
    questions: [
      { key: "햇빛노출", q: "야외 활동(햇빛 노출)은?", opts: ["적음", "보통", "많음"] },
      { key: "자외선차단", q: "자외선 차단제 사용은?", opts: ["거의 안 함", "가끔", "매일"] },
    ],
  },
  {
    title: "케어",
    group: "stage2_4",
    questions: [
      { key: "케어단계", q: "기초 화장품 사용 단계는?", opts: ["1~2단계", "3단계 이상"] },
      { key: "각질관리", q: "각질 관리 빈도는?", opts: ["안 함", "주 1회", "주 2회 이상"] },
    ],
  },
];

const TOTAL = STAGES.reduce((n, s) => n + s.questions.length, 0);

export function S003Survey({
  onSubmit,
}: {
  onSubmit: (
    stage1: Record<string, string>,
    stage2_4: Record<string, string>
  ) => void;
}) {
  const [si, setSi] = useState(0); // 스테이지 index
  const [qi, setQi] = useState(0); // 스테이지 내 질문 index
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [answered, setAnswered] = useState(0);

  const stage = STAGES[si];
  const question = stage.questions[qi];
  const percent = (answered / TOTAL) * 100;
  const clarity = answered / TOTAL; // 답할수록 캐릭터가 선명해짐

  function choose(val: string) {
    const next = { ...answers, [question.key]: val };
    setAnswers(next);
    const nAns = answered + 1;
    setAnswered(nAns);

    // 다음 질문/스테이지로
    if (qi < stage.questions.length - 1) {
      setQi(qi + 1);
      return;
    }
    if (si < STAGES.length - 1) {
      setSi(si + 1);
      setQi(0);
      return;
    }
    // 마지막 → 제출 (그룹별로 분리)
    const s1: Record<string, string> = {};
    const s24: Record<string, string> = {};
    STAGES.forEach((st) => {
      st.questions.forEach((q) => {
        const v = next[q.key];
        if (v) (st.group === "stage1" ? s1 : s24)[q.key] = v;
      });
    });
    onSubmit(s1, s24);
  }

  return (
    <PhoneFrame title={`설문 ${si + 1}/4`}>
      <h2 className="screen-title">「{stage.title}」</h2>

      <div className="card card--soft">
        <Character clarity={clarity} />
        <Gauge percent={percent} />
        <div className="muted" style={{ marginTop: 6 }}>
          답할수록 캐릭터가 선명해져요 ✨
        </div>
      </div>

      {/* 진행 표시 — 단계·문항 번호를 함께 보여 정합성 확보 */}
      <div className="progress-row">
        <span>단계 {si + 1} / {STAGES.length}</span>
        <span>문항 {answered + 1} / {TOTAL}</span>
      </div>

      <h3>{question.q}</h3>
      <div>
        {question.opts.map((o) => (
          <span
            key={o}
            className={`opt ${answers[question.key] === o ? "opt--on" : ""}`}
            onClick={() => choose(o)}
          >
            {o}
          </span>
        ))}
      </div>
      <p className="muted">선택하면 다음 문항으로 넘어갑니다.</p>
    </PhoneFrame>
  );
}
