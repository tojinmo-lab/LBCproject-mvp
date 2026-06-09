// 백엔드(FastAPI) 호출 모음
import type {
  AdListingResponse,
  DiagnosisResult,
  RecommendationList,
  ReportResponse,
} from "./types";

const BASE = "http://localhost:8000";

export async function postDiagnosis(
  image: File,
  stage1: object,
  stage2_4: object
): Promise<DiagnosisResult> {
  const form = new FormData();
  form.append("image", image);
  form.append("consent_sensitive", "true");
  form.append("stage1_state", JSON.stringify(stage1));
  form.append("stage2_4_context", JSON.stringify(stage2_4));
  const res = await fetch(`${BASE}/diagnosis`, { method: "POST", body: form });
  if (!res.ok) throw new Error("진단 요청 실패");
  return res.json();
}

export async function postRecommendations(
  diagnosisId: string
): Promise<RecommendationList> {
  const res = await fetch(`${BASE}/recommendations`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ diagnosis_id: diagnosisId }),
  });
  if (!res.ok) throw new Error("추천 요청 실패");
  return res.json();
}

export async function generateReport(
  recommendationId: string
): Promise<ReportResponse> {
  const res = await fetch(`${BASE}/reports/generate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ recommendation_id: recommendationId }),
  });
  if (!res.ok) throw new Error("리포트 생성 실패");
  return res.json();
}

export async function getListings(category: string): Promise<AdListingResponse> {
  const res = await fetch(
    `${BASE}/listings?category=${encodeURIComponent(category)}`
  );
  if (!res.ok) throw new Error("광고 조회 실패");
  return res.json();
}
