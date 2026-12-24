export type PaperCode = "P1" | "P2" | "P3";

export interface ThemeDef {
  id: string;
  name: string;
  color: string;
}

export interface TopicDef {
  id: number;
  code: string;
  name: string;
  theme: string;
  color: string;
}

export interface YearPaperBreakdown {
  year: number;
  question_count: number;
  difficulty: number;
  rel_path: string;
  topics: Record<string, number>;
  themes: Record<string, number>;
  total: number;
}

export interface SampleQuestion {
  num: number;
  year: number;
  topic_id: number;
  topic_name: string;
  cross_topics: string[];
  snippet: string;
}

export interface ClosenessEntry {
  school: string;
  name: string;
  is_alevel: boolean;
  question_count: number;
  years_count: number;
  difficulty: number;
  difficulty_delta: number;
  difficulty_closeness: number;
  topic_similarity: number;
  cosine_similarity: number;
  js_similarity: number;
  combined_closeness: number;
}

export interface PaperAnalytics {
  paper: PaperCode;
  years_covered: number[];
  paper_count: number;
  question_count: number;
  topic_counts: Record<string, number>;
  topic_pcts: Record<string, number>;
  multi_topic_counts: Record<string, number>;
  theme_counts: Record<string, number>;
  theme_pcts: Record<string, number>;
  by_year: Record<string, YearPaperBreakdown>;
  difficulty: {
    mean: number | null;
    min: number | null;
    max: number | null;
    by_year: Record<string, number>;
    features: Record<string, number>;
  };
  closeness_to_alevel?: ClosenessEntry;
  samples: SampleQuestion[];
}

export interface SchoolAnalytics {
  code: string;
  name: string;
  is_alevel: boolean;
  pdf_count: number;
  years_covered: number[];
  total_questions: number;
  papers: Record<PaperCode, PaperAnalytics>;
}

export interface MdsPoint {
  school: string;
  name: string;
  is_alevel: boolean;
  x: number;
  y: number;
  difficulty: number;
  difficulty_delta: number;
  topic_similarity: number;
  combined_closeness: number;
  nearest_peers: { school: string; similarity: number }[];
}

export interface PaperClosenessBundle {
  paper: PaperCode;
  alevel_difficulty: number;
  schools: string[];
  rankings: ClosenessEntry[];
  matrix: number[][];
  mds_points: MdsPoint[];
}

export interface AnalyticsDataset {
  meta: {
    title: string;
    syllabus: string;
    total_pdfs: number;
    readable_pdfs: number;
    canonical_papers: number;
    total_questions: number;
    jc_count: number;
    years_jc: number[];
    years_alevel: number[];
    alevel_2026_note: string;
    methodology: {
      difficulty: string;
      closeness: string;
    };
  };
  themes: ThemeDef[];
  topics: TopicDef[];
  school_order: string[];
  schools: Record<string, SchoolAnalytics>;
  closeness_by_paper: Record<PaperCode, PaperClosenessBundle>;
}
