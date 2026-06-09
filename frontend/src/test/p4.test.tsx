/**
 * P4 완료 조건 인수 테스트 (PRD 10장)
 *  Given 진단 완료 → When S-004 → S-005 → S-006 이동
 *  Then 6카테고리 렌더링(화장품 충실/나머지 샘플) · 광고 영역 분리 표시
 *
 * 백엔드는 fetch를 mock으로 대체해 화면 흐름만 검증한다.
 */
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, test, vi } from "vitest";
import { App } from "../App";

// ── 백엔드 응답 mock ──────────────────────────────────────────────
const DIAG = {
  id: "d1",
  user_id: "u1",
  image_quality_q: 0.9,
  scores: { 색소: "중등도", 수분: "보통", 주름: "경도", 탄력: "양호", 모공: "양호" },
  scores_display: {
    색소: "중등도(추정)", 수분: "보통(추정)", 주름: "경도(추정)",
    탄력: "양호(추정)", 모공: "양호(추정)",
  },
  confidence: { 색소: "보통", 수분: "보통", 주름: "보통", 탄력: "보통", 모공: "보통" },
  needs_recapture: false,
  message: "분석 완료",
};

const RECS = {
  diagnosis_id: "d1",
  concern_indicators: ["색소", "수분", "주름"],
  recommended: [
    { id: "r1", rank: 1, type: "추천", target_indicator: "색소",
      ingredient: { id: 1, name: "나이아신아마이드", inci: "Niacinamide", category: "화장품", evidence_tier: "A", source_refs: ["식약처 고시"] }, note: "" },
    { id: "r2", rank: 2, type: "추천", target_indicator: "색소",
      ingredient: { id: 2, name: "비타민C(건기식)", inci: "Ascorbic Acid", category: "건강기능식품", evidence_tier: "B", source_refs: ["식약처"] }, note: "" },
    { id: "r3", rank: 3, type: "참고", target_indicator: "주름",
      ingredient: { id: 3, name: "LED마스크", inci: "LED", category: "뷰티디바이스", evidence_tier: "C", source_refs: [] }, note: "근거 제한" },
  ],
  reference: [
    { id: "r4", rank: 4, type: "참고", target_indicator: "색소",
      ingredient: { id: 4, name: "감초추출물", inci: "Licorice", category: "화장품", evidence_tier: "C", source_refs: [] }, note: "근거 제한" },
  ],
  message: "",
};

const REPORT = {
  recommendation_id: "r1",
  ingredient_name: "나이아신아마이드",
  target_indicator: "색소",
  report: {
    block1_diagnosis_link: "진단 연결", block2_efficacy: "효능",
    block3_mechanism: "원리", block4_evidence: { citations: ["식약처 고시"], evidence_tier: "A", note: "근거" },
    block5_usage: "사용", efficacy_allowed: true, review: { approved: true, issues: [] }, mode: "mock",
  },
  bridge_copy: "습관만으로는 한계가 있어요.",
};

function listing(cat: string) {
  return { category: cat, label: "광고", listings: [
    { id: "a-" + cat, partner_name: cat + " 파트너", category: cat, content: { title: "광고제목", description: "설명" }, is_ad: true },
  ] };
}

beforeEach(() => {
  globalThis.fetch = vi.fn(async (url: any, opts: any) => {
    const u = String(url);
    const method = (opts?.method || "GET").toUpperCase();
    let body: any = {};
    if (u.includes("/diagnosis") && method === "POST") body = DIAG;
    else if (u.includes("/recommendations") && method === "POST") body = RECS;
    else if (u.includes("/reports/generate")) body = REPORT;
    else if (u.includes("/listings")) {
      const cat = decodeURIComponent(u.split("category=")[1] || "");
      body = listing(cat);
    }
    return { ok: true, json: async () => body } as Response;
  }) as any;
});

// 설문의 첫 옵션을 끝까지 선택해 진단까지 진행
async function answerAllSurvey(user: ReturnType<typeof userEvent.setup>) {
  for (let i = 0; i < 12; i++) {
    const opts = document.querySelectorAll(".opt");
    if (opts.length === 0) break; // 설문 종료
    await user.click(opts[0] as Element);
  }
}

test("P4: 진단 → S-004 → S-005(6카테고리·광고분리) → S-006 이동", async () => {
  const user = userEvent.setup();
  const { container } = render(<App />);

  // S-001 동의 → 시작
  await user.click(screen.getByRole("checkbox"));
  await user.click(screen.getByText("진단 시작하기"));

  // S-002 사진 업로드 → 다음
  const fileInput = container.querySelector('input[type="file"]') as HTMLInputElement;
  await user.upload(fileInput, new File([new Uint8Array([1, 2, 3])], "f.jpg", { type: "image/jpeg" }));
  await user.click(screen.getByText("다음 (설문으로)"));

  // S-003 설문 전부 응답
  await answerAllSurvey(user);

  // S-004 1단계 리포트 — 제품 없이 진단·원인·행동만
  await waitFor(() => expect(screen.getByText("진단 결과 (추정)")).toBeInTheDocument());
  expect(screen.getByText(/제품 없음/)).toBeInTheDocument();
  expect(screen.queryByText("제품 보기 →")).toBeNull(); // 1단계엔 제품 없음

  // → S-005 솔루션 허브
  await user.click(screen.getByText("맞춤 솔루션 보기 →"));
  await waitFor(() => expect(screen.getByText(/핵심 고민/)).toBeInTheDocument());

  // 6카테고리 렌더링 확인
  for (const cat of ["화장품", "건강기능식품", "뷰티디바이스", "운동·웰니스", "에스테틱", "시술"]) {
    expect(screen.getAllByText(cat).length).toBeGreaterThan(0);
  }
  // 광고 라벨 + 시술 정보제공
  expect(screen.getAllByText("광고").length).toBeGreaterThan(0);
  expect(screen.getByText("정보 제공")).toBeInTheDocument();

  // 광고 영역 분리: ad-zone 안에 제휴(운동·웰니스)는 있고 추천(화장품)은 없다
  const adZone = container.querySelector(".ad-zone") as HTMLElement;
  expect(adZone).toBeTruthy();
  expect(adZone.textContent).toContain("운동·웰니스");
  expect(adZone.textContent).not.toContain("화장품");

  // → S-006 화장품 상세
  const cosmeticRow = screen.getByText("화장품").closest(".cat-row") as HTMLElement;
  await user.click(cosmeticRow);
  await waitFor(() => expect(screen.getByText("화장품 솔루션")).toBeInTheDocument());

  // 추천/참고 구분 + 화장품 성분 노출
  expect(screen.getByText("나이아신아마이드")).toBeInTheDocument();
  expect(screen.getByText("추천 성분 (근거 있음)")).toBeInTheDocument();
});
