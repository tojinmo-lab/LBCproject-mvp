// 백엔드(FastAPI) 호출 모음
import type {
  AdListingResponse,
  DiagnosisResult,
  RecommendationList,
  ReportResponse,
} from "./types";

// 배포 시 Vercel 환경변수 VITE_API_BASE 에 백엔드(Railway) 주소를 넣는다.
// 로컬에서는 기본값(localhost:8000) 사용.
const BASE = import.meta.env.VITE_API_BASE ?? "http://localhost:8000";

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

// ── P5: 피드백 / 집계 / 재진단 ──────────────────────────────────
export function logFeedback(
  event_type: string,
  recommendation_id?: string | null,
  value: object = {}
): void {
  // 기록은 화면 흐름을 막지 않도록 fire-and-forget
  fetch(`${BASE}/feedback`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ event_type, recommendation_id: recommendation_id ?? null, value }),
  }).catch(() => {});
}

export async function getFeedbackStats(): Promise<any> {
  const res = await fetch(`${BASE}/feedback/stats`);
  if (!res.ok) throw new Error("집계 조회 실패");
  return res.json();
}

export async function compareDiagnosis(current: string, previous: string): Promise<any> {
  const res = await fetch(
    `${BASE}/diagnosis/compare?current=${current}&previous=${previous}`
  );
  if (!res.ok) throw new Error("비교 조회 실패");
  return res.json();
}
