// 백엔드 응답 타입(필요한 부분만)

export interface DiagnosisResult {
  id: string;
  user_id: string;
  image_quality_q: number;
  scores: Record<string, string>;
  scores_display: Record<string, string>;
  confidence: Record<string, string>;
  needs_recapture: boolean;
  message: string;
}

export interface IngredientOut {
  id: number;
  name: string;
  inci: string;
  category: string;
  evidence_tier: string;
  source_refs: string[];
}

export interface RecommendationItem {
  id: string;
  rank: number;
  type: string; // '추천' | '참고'
  target_indicator: string;
  ingredient: IngredientOut;
  note: string;
}

export interface RecommendationList {
  diagnosis_id: string;
  concern_indicators: string[];
  recommended: RecommendationItem[];
  reference: RecommendationItem[];
  message: string;
}

export interface FiveBlockReport {
  block1_diagnosis_link: string;
  block2_efficacy: string;
  block3_mechanism: string;
  block4_evidence: { citations: string[]; evidence_tier: string; note: string };
  block5_usage: string;
  efficacy_allowed: boolean;
  review: { approved: boolean; issues: string[] };
  mode: string;
}

export interface ReportResponse {
  recommendation_id: string;
  ingredient_name: string;
  target_indicator: string;
  report: FiveBlockReport;
  bridge_copy: string;
}

export interface AdListing {
  id: string;
  partner_name: string;
  category: string;
  content: Record<string, string>;
  is_ad: boolean;
}

export interface AdListingResponse {
  category: string;
  label: string;
  listings: AdListing[];
}
