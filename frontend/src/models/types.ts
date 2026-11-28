// Models: TypeScript mirrors of the API's response schemas (backend/app/schemas).
export const PLANES = ["sagittal", "coronal", "axial"] as const;
export const TASKS = ["abnormal", "acl", "meniscus"] as const;
export type Plane = (typeof PLANES)[number];
export type Task = (typeof TASKS)[number];
export type Mode = "fast" | "full";
export const TASK_LABEL: Record<Task, string> = { abnormal: "Abnormal", acl: "ACL tear", meniscus: "Meniscal tear" };

export interface User { id: number; name: string; email: string; created_at: string }
export interface TokenOut { access_token: string; user: User }

export interface AnalysisSummary {
  id: number; exam_id: number; mode: Mode; status: "queued" | "running" | "done" | "failed"; demo: boolean; backend: string;
  probabilities: Record<Task, number> | null; thresholds: Record<Task, number> | null; calls: Record<Task, boolean> | null;
  calls_reliable: boolean | null; uncertain: Record<Task, boolean> | null; latency_ms: number | null; report_source: string; created_at: string;
  exam_title?: string;
}

export interface Exam {
  id: number; title: string; patient_ref: string; notes: string; source: "upload" | "sample"; n_slices: Record<Plane, number>;
  reference_labels: Partial<Record<Task, boolean>> | null; created_at: string; latest: AnalysisSummary | null; analysis_count: number;
}

export interface EngineResult {
  mode: Mode; slices_per_plane: number; n_folds_used: number; backend: string; demo: boolean; latency_ms: number;
  total_slices_in_exam: Record<Plane, number>; slices_used: Record<Plane, number[]>;
  contributions: Record<Task, Record<Plane, number[]>>; contribution_bias: Record<Task, number>;
  probabilities: Record<Task, number>; thresholds: Record<Task, number>; calls: Record<Task, boolean>; calls_reliable: boolean;
  uncertain: Record<Task, boolean>; fold_probabilities: Record<Task, number[]>; fold_spread: Record<Task, number>; mean_logit: Record<Task, number>;
}

export interface Analysis {
  id: number; exam_id: number; mode: Mode; status: AnalysisSummary["status"]; error: string | null; result: EngineResult | null;
  report_text: string; report_source: string; trace: { tool: string; args: Record<string, unknown>; result_keys: string[] }[];
  rejected_numbers: string[]; backend: string; demo: boolean; latency_ms: number | null; created_at: string; finished_at: string | null;
}

export interface ChatMessage { id: number; role: "user" | "assistant"; content: string; source: string; created_at: string }
export interface ChatReply { user: ChatMessage; assistant: ChatMessage; trace: unknown[] }

export interface Status {
  app: string; version: string; backend: string; demo: boolean; folds: number[]; llm_configured: boolean; llm_model: string | null;
  kb_notes: number; database: string; performance: Record<string, Record<string, Record<string, number | string>>>;
}
export interface KBDoc { id: string; title: string; source: string; text: string; score: number | null }
export interface Stats {
  exams: number; analyses: number; sample_exams: number; avg_latency_ms: number | null; uncertain_results: number;
  mean_probability: Record<Task, number | null>; positive_rate_full_mode: Record<Task, number | null>; recent: AnalysisSummary[];
}
