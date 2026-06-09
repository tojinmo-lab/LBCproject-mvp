import { useState } from "react";
import { generateReport, logFeedback, postDiagnosis, postRecommendations } from "./api";
import type { DiagnosisResult, RecommendationList } from "./types";
import { Character, PhoneFrame } from "./ui";
import { S001Onboarding } from "./screens/S001_Onboarding";
import { S002Capture } from "./screens/S002_Capture";
import { S003Survey } from "./screens/S003_Survey";
import { S004Report1 } from "./screens/S004_Report1";
import { S005Hub } from "./screens/S005_Hub";
import { S006Detail } from "./screens/S006_Detail";
import { S007MyPage } from "./screens/S007_MyPage";
import { S008ReDiagnosis } from "./screens/S008_ReDiagnosis";

type Step =
  | "onboarding"
  | "capture"
  | "survey"
  | "loading"
  | "report1"
  | "hub"
  | "detail"
  | "mypage"
  | "compare"
  | "error";

export function App() {
  const [step, setStep] = useState<Step>("onboarding");
  const [file, setFile] = useState<File | null>(null);
  const [diagnosis, setDiagnosis] = useState<DiagnosisResult | null>(null);
  const [recs, setRecs] = useState<RecommendationList | null>(null);
  const [bridge, setBridge] = useState("");
  const [category, setCategory] = useState("화장품");
  const [errMsg, setErrMsg] = useState("");
  const [stage1, setStage1] = useState<Record<string, string>>({});
  const [stage24, setStage24] = useState<Record<string, string>>({});
  const [prevDiagId, setPrevDiagId] = useState<string | null>(null);

  async function runAnalysis(
    s1: Record<string, string>,
    s24: Record<string, string>
  ) {
    if (!file) return;
    setStage1(s1);
    setStage24(s24);
    const stage1 = s1;
    const stage2_4 = s24;
    const prev = diagnosis?.id ?? null; // 재진단이면 직전 진단을 보관
    setStep("loading");
    try {
      const diag = await postDiagnosis(file, stage1, stage2_4);
      if (diag.needs_recapture) {
        setErrMsg(diag.message || "사진 품질이 낮아 재촬영이 필요합니다.");
        setStep("error");
        return;
      }
      setPrevDiagId(prev);
      setDiagnosis(diag);
      const rec = await postRecommendations(diag.id);
      setRecs(rec);
      // 납득의 다리(F4): 1순위 추천으로 전환 카피 생성
      if (rec.recommended[0]) {
        try {
          const rep = await generateReport(rec.recommended[0].id);
          setBridge(rep.bridge_copy);
        } catch {
          /* 카피 없어도 진행 */
        }
      }
      setStep("report1");
    } catch (e) {
      setErrMsg("서버 통신에 실패했습니다. 백엔드가 켜져 있는지 확인하세요.");
      setStep("error");
    }
  }

  if (step === "onboarding")
    return <S001Onboarding onStart={() => setStep("capture")} />;

  if (step === "capture")
    return <S002Capture onNext={(f) => { setFile(f); setStep("survey"); }} />;

  if (step === "survey")
    return <S003Survey onSubmit={runAnalysis} />;

  if (step === "loading")
    return (
      <PhoneFrame title="분석 중">
        <div className="center">
          <Character animate size={110} />
          <p>진단 결과를 분석하고 있어요…</p>
          <p className="muted">캐릭터가 점점 선명해집니다 ✨</p>
        </div>
      </PhoneFrame>
    );

  if (step === "error")
    return (
      <PhoneFrame title="안내">
        <div className="card card--soft center">
          <div style={{ fontSize: 40 }}>⚠️</div>
          <p>{errMsg}</p>
        </div>
        <button className="btn" onClick={() => setStep("capture")}>다시 촬영하기</button>
      </PhoneFrame>
    );

  if (step === "report1" && diagnosis && recs)
    return (
      <S004Report1
        diagnosis={diagnosis}
        concerns={recs.concern_indicators}
        bridge={bridge}
        stage1={stage1}
        context={stage24}
        onNext={() => {
          logFeedback("조회", null, { scope: "솔루션허브" }); // 1→2단계 전환 기록
          setStep("hub");
        }}
      />
    );

  if (step === "hub" && recs)
    return (
      <S005Hub
        recommendations={recs}
        onSelectCategory={(c) => { setCategory(c); setStep("detail"); }}
        onMyPage={() => setStep("mypage")}
      />
    );

  if (step === "detail" && recs)
    return (
      <S006Detail
        category={category}
        recommendations={recs}
        onBack={() => setStep("hub")}
      />
    );

  if (step === "mypage" && diagnosis)
    return (
      <S007MyPage
        diagnosis={diagnosis}
        hasPrev={!!prevDiagId}
        onRestart={() => { setFile(null); setStep("capture"); }}
        onCompare={() => setStep("compare")}
        onBack={() => setStep("hub")}
      />
    );

  if (step === "compare" && diagnosis && prevDiagId)
    return (
      <S008ReDiagnosis
        current={diagnosis.id}
        previous={prevDiagId}
        onBack={() => setStep("mypage")}
      />
    );

  return (
    <PhoneFrame title="LBC">
      <p>화면을 불러올 수 없습니다.</p>
      <button className="btn" onClick={() => setStep("onboarding")}>처음으로</button>
    </PhoneFrame>
  );
}
