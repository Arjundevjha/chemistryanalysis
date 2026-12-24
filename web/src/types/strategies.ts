import type { PaperCode } from "./analytics";

export type PillarId = "physical" | "inorganic" | "organic" | "synthesis";

export interface StrategyPillar {
  id: PillarId;
  roman: string;
  name: string;
  description: string;
  color: string;
}

export type StrategyDiagramId =
  | "chem_energy_cycle"
  | "chem_boltzmann_curve"
  | "chem_titration_buffer"
  | "chem_sn1_sn2_profile"
  | "chem_d_orbital_splitting"
  | "chem_electrochem_cell";

export interface StrategyExample {
  id: string;
  source: string;
  school: string;
  year: number;
  paper: PaperCode;
  question_num: number;
  topic: string;
  marks: number;
  qp_file: string;
  ans_file: string;
  diagram_id?: StrategyDiagramId;
  diagram_solution_id?: StrategyDiagramId;
  question: string;
  solution_steps: string[];
  final_answer: string;
  examiner_note: string;
}

export interface StrategyStats {
  primary_count: number;
  appearance_count: number;
  share_pct: number;
  by_paper: Record<PaperCode, number>;
  by_source: {
    alevel: number;
    jc: number;
  };
  top_topics: {
    name: string;
    count: number;
  }[];
}

export interface AnsweringStrategy {
  id: string;
  pillar: PillarId;
  pillar_name: string;
  pillar_roman: string;
  pillar_color: string;
  title: string;
  tagline: string;
  papers: PaperCode[];
  notes_chapters: string[];
  trigger_cues: string[];
  step_by_step: string[];
  mark_scheme_rules: string[];
  common_traps: string[];
  stats: StrategyStats;
  examples: StrategyExample[];
}

export interface StrategiesDataset {
  meta: {
    total_strategies: number;
    total_examples: number;
    total_questions_scanned: number;
    direct_match_pct: number;
    canonical_exam_sets: number;
    notes_chapters_mined: number;
    unique_example_schools: number;
    note: string;
  };
  pillars: StrategyPillar[];
  strategies: AnsweringStrategy[];
}
