// Controller layer: every HTTP call to the FastAPI backend goes through here.
import type { Analysis, AnalysisSummary, ChatMessage, ChatReply, Exam, KBDoc, Mode, Plane, Stats, Status, TokenOut, User } from "../models/types";

const BASE = (import.meta.env.VITE_API_URL as string | undefined) ?? "";
const TOKEN_KEY = "knee_token";

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

export const getToken = () => localStorage.getItem(TOKEN_KEY);
export const setToken = (t: string | null) => (t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY));

async function readError(r: Response): Promise<string> {
  try {
    const body = await r.json();
    if (typeof body.detail === "string") return body.detail;
    if (Array.isArray(body.detail)) return body.detail.map((d: { loc?: string[]; msg: string }) => `${(d.loc ?? []).slice(1).join(".")}: ${d.msg}`).join("; ");
  } catch { /* not JSON */ }
  return `${r.status} ${r.statusText}`;
}

async function raw(path: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers);
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (init.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  let r: Response;
  try { r = await fetch(BASE + path, { ...init, headers }); }
  catch { throw new ApiError(0, "Cannot reach the server. Is the backend running?"); }
  if (!r.ok) {
    if (r.status === 401 && token) { setToken(null); window.dispatchEvent(new Event("auth:logout")); }
    throw new ApiError(r.status, await readError(r));
  }
  return r;
}

async function json<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await raw(path, init);
  return r.status === 204 ? (undefined as T) : r.json();
}
const body = (data: unknown) => JSON.stringify(data);

export const api = {
  // auth
  login: (email: string, password: string) => json<TokenOut>("/api/auth/login", { method: "POST", body: body({ email, password }) }),
  register: (name: string, email: string, password: string) => json<TokenOut>("/api/auth/register", { method: "POST", body: body({ name, email, password }) }),
  me: () => json<User>("/api/auth/me"),
  // system
  status: () => json<Status>("/api/system/status"),
  stats: () => json<Stats>("/api/stats"),
  kb: () => json<KBDoc[]>("/api/kb"),
  kbSearch: (q: string) => json<KBDoc[]>(`/api/kb/search?q=${encodeURIComponent(q)}`),
  // exams
  exams: (q = "") => json<Exam[]>(`/api/exams?q=${encodeURIComponent(q)}`),
  exam: (id: number) => json<Exam>(`/api/exams/${id}`),
  createExam: (form: FormData) => json<Exam>("/api/exams", { method: "POST", body: form }),
  sampleExam: (title?: string) => json<Exam>("/api/exams/sample", { method: "POST", body: body({ title: title ?? "Synthetic sample exam" }) }),
  updateExam: (id: number, patch: Partial<Pick<Exam, "title" | "patient_ref" | "notes">>) => json<Exam>(`/api/exams/${id}`, { method: "PATCH", body: body(patch) }),
  deleteExam: (id: number) => json<void>(`/api/exams/${id}`, { method: "DELETE" }),
  // analyses
  startAnalysis: (examId: number, mode: Mode) => json<Analysis>(`/api/exams/${examId}/analyses`, { method: "POST", body: body({ mode }) }),
  analyses: (examId: number) => json<AnalysisSummary[]>(`/api/exams/${examId}/analyses`),
  analysis: (id: number) => json<Analysis>(`/api/analyses/${id}`),
  deleteAnalysis: (id: number) => json<void>(`/api/analyses/${id}`, { method: "DELETE" }),
  // chat
  chatHistory: (examId: number) => json<ChatMessage[]>(`/api/exams/${examId}/chat`),
  chatAsk: (examId: number, message: string) => json<ChatReply>(`/api/exams/${examId}/chat`, { method: "POST", body: body({ message }) }),
  chatClear: (examId: number) => json<void>(`/api/exams/${examId}/chat`, { method: "DELETE" }),
};

/** Images and downloads need the Authorization header, so they are fetched and turned into blob URLs. */
const imageCache = new Map<string, Promise<string>>();
export function sliceUrl(examId: number, plane: Plane, index: number, size?: number): Promise<string> {
  const path = `/api/exams/${examId}/slices/${plane}/${index}${size ? `?size=${size}` : ""}`;
  let p = imageCache.get(path);
  if (!p) {
    p = raw(path).then((r) => r.blob()).then((b) => URL.createObjectURL(b));
    p.catch(() => imageCache.delete(path));
    imageCache.set(path, p);
  }
  return p;
}

export async function download(path: string, filename: string) {
  const blob = await (await raw(path)).blob();
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = filename; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
