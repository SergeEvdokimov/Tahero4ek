export type ChessRiskFactor = {
  feature: string;
  label: string;
  value: string | number | boolean | null;
  shap: number;
};

export type ChessRiskMove = {
  ply: number;
  move_number: number;
  move_san: string;
  move_uci: string;
  fen_before: string;
  eval_before_cp: number;
  eval_after_cp: number;
  eval_loss_cp: number;
  clock_before_seconds: number | null;
  clock_after_seconds: number | null;
  risk_h1: number;
  risk_h1_percent: number;
  risk_h3: number;
  risk_h3_percent: number;
  actual_h1: boolean;
  actual_h3: boolean;
  h3_factors?: {
    risk_up: ChessRiskFactor[];
    risk_down: ChessRiskFactor[];
  };
};

export type ChessRiskSummary = {
  analysed_own_moves: number;
  serious_mistakes: number;
  max_h1_percent: number;
  max_h3_percent: number;
  max_h3_move_number: number;
};

export type ChessRiskResponse = {
  supported: boolean;
  status: "none" | "pending" | "running" | "done" | "failed";
  model_version: string | null;
  threshold_cp: number;
  summary: ChessRiskSummary | null;
  moves: ChessRiskMove[];
  updated_at: string | null;
};
