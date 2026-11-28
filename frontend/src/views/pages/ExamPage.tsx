import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, ApiError, download } from "../../controllers/api";
import { useAnalysisPolling, useLoad } from "../../controllers/hooks";
import { TASK_LABEL, type Mode, type Plane, type Task } from "../../models/types";
import ChatPanel from "../components/ChatPanel";
import EvidencePanel from "../components/EvidencePanel";
import Markdown from "../components/Markdown";
import ProbabilityCards from "../components/ProbabilityCards";
import SliceViewer from "../components/SliceViewer";

export default function ExamPage() {
  const examId = Number(useParams().id);
  const nav = useNavigate();
  const exam = useLoad(() => api.exam(examId), [examId]);
  const analyses = useLoad(() => api.analyses(examId), [examId]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [task, setTask] = useState<Task>("acl");
  const [plane, setPlane] = useState<Plane>("sagittal");
  const [index, setIndex] = useState(0);
  const [starting, setStarting] = useState<Mode | null>(null), [err, setErr] = useState("");
  const [editing, setEditing] = useState(false), [draft, setDraft] = useState({ title: "", patient_ref: "", notes: "" });

  useEffect(() => { setSelectedId(null); }, [examId]);
  useEffect(() => { if (exam.data) { setIndex(Math.floor(exam.data.n_slices[plane] / 2)); } /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [exam.data?.id]);
  useEffect(() => {
    if (selectedId == null && analyses.data?.length) setSelectedId((analyses.data.find((a) => a.status === "done") ?? analyses.data[0]).id);
  }, [analyses.data, selectedId]);

  const polled = useAnalysisPolling(selectedId, () => { analyses.reload(); exam.reload(); });
  const analysis = polled && polled.id === selectedId ? polled : null;
  const result = analysis?.result ?? null;

  const contribution = useMemo(() => {
    if (!result) return {};
    return Object.fromEntries(result.slices_used[plane].map((s, i) => [s, result.contributions[task][plane][i]])) as Record<number, number>;
  }, [result, plane, task]);

  if (exam.loading) return <p className="muted">Loading</p>;
  if (exam.error || !exam.data) return <div className="error">{exam.error || "Exam not found"} <Link to="/exams">Back to exams</Link></div>;
  const e = exam.data;

  async function run(mode: Mode) {
    setStarting(mode); setErr("");
    try { const a = await api.startAnalysis(examId, mode); setSelectedId(a.id); analyses.reload(); }
    catch (x) { setErr(x instanceof ApiError ? x.message : String(x)); }
    finally { setStarting(null); }
  }
  async function removeAnalysis() {
    if (!analysis || !confirm(`Delete analysis #${analysis.id}?`)) return;
    try { await api.deleteAnalysis(analysis.id); setSelectedId(null); analyses.reload(); exam.reload(); } catch (x) { setErr(x instanceof ApiError ? x.message : String(x)); }
  }
  async function removeExam() {
    if (!confirm(`Delete “${e.title}” with all its analyses and chat?`)) return;
    try { await api.deleteExam(examId); nav("/exams"); } catch (x) { setErr(x instanceof ApiError ? x.message : String(x)); }
  }
  async function save() {
    try { await api.updateExam(examId, draft); setEditing(false); exam.reload(); } catch (x) { setErr(x instanceof ApiError ? x.message : String(x)); }
  }
  const jump = (p: Plane, s: number) => { setPlane(p); setIndex(s); window.scrollTo({ top: 0, behavior: "smooth" }); };
  const busy = analysis && (analysis.status === "queued" || analysis.status === "running");

  return (
    <>
      <div className="card">
        {editing ? (
          <div className="stack">
            <label>Title<input value={draft.title} onChange={(x) => setDraft({ ...draft, title: x.target.value })} /></label>
            <label>Patient reference<input value={draft.patient_ref} onChange={(x) => setDraft({ ...draft, patient_ref: x.target.value })} /></label>
            <label>Notes<textarea rows={2} value={draft.notes} onChange={(x) => setDraft({ ...draft, notes: x.target.value })} /></label>
            <div className="row"><button className="primary" onClick={save} disabled={!draft.title.trim()}>Save</button><button onClick={() => setEditing(false)}>Cancel</button></div>
          </div>
        ) : (
          <div className="row between wrap">
            <div>
              <h2 style={{ margin: 0 }}>{e.title} {e.source === "sample" && <span className="tag">synthetic sample, not real MRI</span>}</h2>
              <div className="small muted">Patient ref: {e.patient_ref || "–"} · {e.n_slices.sagittal}/{e.n_slices.coronal}/{e.n_slices.axial} slices (sagittal/coronal/axial) · uploaded {new Date(e.created_at + "Z").toLocaleString()}</div>
              {e.notes && <div className="small">{e.notes}</div>}
            </div>
            <div className="row"><button onClick={() => { setDraft({ title: e.title, patient_ref: e.patient_ref, notes: e.notes }); setEditing(true); }}>Edit</button><button className="danger" onClick={removeExam}>Delete exam</button></div>
          </div>)}
      </div>
      {err && <div className="error">{err}</div>}

      <div className="grid2 top">
        <SliceViewer examId={examId} nSlices={e.n_slices} plane={plane} index={index} onChange={(p, i) => { setPlane(p); setIndex(i); }}
          used={result?.slices_used[plane]} contribution={contribution} taskLabel={TASK_LABEL[task]} />
        <div className="card">
          <h3>Analysis</h3>
          <div className="row wrap">
            <button className="primary" onClick={() => run("fast")} disabled={!!starting || !!busy}>{starting === "fast" ? "Starting" : "Run fast analysis"}</button>
            <button onClick={() => run("full")} disabled={!!starting || !!busy}>{starting === "full" ? "Starting" : "Run full analysis"}</button>
          </div>
          <p className="small muted">Fast uses 8 slices per plane, full uses 16. Threshold calls are only reliable in full mode.</p>
          {(analyses.data?.length ?? 0) > 0 && (
            <label>History<select value={selectedId ?? ""} onChange={(x) => setSelectedId(Number(x.target.value))}>
              {analyses.data!.map((a) => <option key={a.id} value={a.id}>#{a.id} · {a.mode} · {a.status} · {new Date(a.created_at + "Z").toLocaleTimeString()}</option>)}</select></label>)}
          {busy && <div className="notice">Analysis {analysis!.status}… this page updates automatically.</div>}
          {analysis?.status === "failed" && <div className="error">Analysis failed: {analysis.error}</div>}
          {!selectedId && !analyses.loading && <p className="muted">No analysis yet. Run one to see probabilities and evidence.</p>}
          {analysis?.status === "done" && result && (
            <>
              {analysis.demo && <div className="notice">DEMO MODE: placeholder numbers, not model output.</div>}
              <div className="small muted">Backend {analysis.backend} · {result.n_folds_used} fold model(s) · {result.slices_per_plane} slices/plane · {analysis.latency_ms} ms</div>
              <div className="row wrap" style={{ marginTop: 8 }}>
                <button onClick={() => download(`/api/analyses/${analysis.id}/report.pdf`, `knee-report-exam${examId}-analysis${analysis.id}.pdf`).catch((x) => setErr(String(x.message ?? x)))}>Download PDF</button>
                <button onClick={() => download(`/api/analyses/${analysis.id}/report.md`, `knee-report-exam${examId}-analysis${analysis.id}.md`).catch((x) => setErr(String(x.message ?? x)))}>Download Markdown</button>
                <button className="link danger" onClick={removeAnalysis}>Delete analysis</button>
              </div>
            </>)}
        </div>
      </div>

      {analysis?.status === "done" && result && (
        <>
          <ProbabilityCards result={result} reference={e.reference_labels} />
          <EvidencePanel examId={examId} result={result} task={task} onTask={setTask} onJump={jump} />
          <div className="card">
            <div className="row between wrap"><h3>Report</h3>
              <span className={`tag ${analysis.report_source === "llm" ? "ok" : ""}`}>{analysis.report_source === "llm" ? "LLM agent report, numbers checked against tool outputs" : "Template report"}</span></div>
            {analysis.rejected_numbers.length > 0 && <div className="notice">The LLM text was rejected because it stated numbers no tool returned ({analysis.rejected_numbers.join(", ")}). The template report is shown instead.</div>}
            <Markdown text={analysis.report_text} />
            {analysis.trace.length > 0 && (
              <details><summary>Agent trace ({analysis.trace.length} tool calls)</summary>
                <table className="table small"><tbody>{analysis.trace.map((t, i) => <tr key={i}><td><code>{t.tool}</code></td><td><code>{JSON.stringify(t.args)}</code></td><td className="muted">{t.result_keys.join(", ")}</td></tr>)}</tbody></table></details>)}
          </div>
        </>)}

      <ChatPanel examId={examId} hasAnalysis={(analyses.data ?? []).some((a) => a.status === "done")} />
    </>
  );
}
