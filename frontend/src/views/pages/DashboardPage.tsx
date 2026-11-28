import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, ApiError } from "../../controllers/api";
import { useLoad } from "../../controllers/hooks";
import { TASKS, TASK_LABEL } from "../../models/types";

const pct = (v: number | null | undefined) => (v == null ? "–" : `${(v * 100).toFixed(0)}%`);

export default function DashboardPage() {
  const stats = useLoad(() => api.stats(), []);
  const status = useLoad(() => api.status(), []);
  const nav = useNavigate();
  const [busy, setBusy] = useState(false), [err, setErr] = useState("");
  const s = stats.data;

  async function sample() {
    setBusy(true); setErr("");
    try { const e = await api.sampleExam(); nav(`/exams/${e.id}`); } catch (x) { setErr(x instanceof ApiError ? x.message : String(x)); setBusy(false); }
  }

  if (stats.loading) return <p className="muted">Loading</p>;
  if (stats.error || !s) return <div className="error">{stats.error || "Could not load the dashboard"}</div>;
  return (
    <>
      <div className="row between wrap"><h2>Dashboard</h2>
        <div className="row"><button onClick={sample} disabled={busy}>{busy ? "Creating" : "Create synthetic sample exam"}</button><Link className="button primary" to="/exams/new">Upload exam</Link></div>
      </div>
      {err && <div className="error">{err}</div>}
      {status.data?.demo && <div className="notice">Demo mode: no trained models are in <code>backend/artifacts/</code>, so all numbers are placeholders generated for development, not model output. See the README to plug in the Colab artifacts.</div>}
      <div className="cards4">
        <div className="card"><div className="muted small">Exams</div><div className="big">{s.exams}</div><div className="small muted">{s.sample_exams} synthetic</div></div>
        <div className="card"><div className="muted small">Finished analyses</div><div className="big">{s.analyses}</div></div>
        <div className="card"><div className="muted small">Average latency</div><div className="big">{s.avg_latency_ms == null ? "–" : `${s.avg_latency_ms.toFixed(0)} ms`}</div></div>
        <div className="card"><div className="muted small">Exams flagged uncertain</div><div className="big">{s.uncertain_results}</div><div className="small muted">on latest analysis</div></div>
      </div>
      <div className="grid2">
        <div className="card">
          <h3>Mean probability across latest analyses</h3>
          {TASKS.map((t) => (<div key={t} className="barrow"><span>{TASK_LABEL[t]}</span><div className="meter"><div className="fill" style={{ width: `${(s.mean_probability[t] ?? 0) * 100}%` }} /></div><b>{pct(s.mean_probability[t])}</b></div>))}
          <div className="small muted">Positive rate at tuned threshold (full-mode analyses only): {TASKS.map((t) => `${TASK_LABEL[t]} ${pct(s.positive_rate_full_mode[t])}`).join(" · ")}</div>
        </div>
        <div className="card">
          <h3>Recent analyses</h3>
          {s.recent.length === 0 && <p className="muted">Nothing yet. Create a sample exam or upload one.</p>}
          <table className="table"><tbody>
            {s.recent.map((a) => (
              <tr key={a.id}><td><Link to={`/exams/${a.exam_id}`}>{a.exam_title}</Link></td><td>{a.mode}</td>
                <td className="small">{a.probabilities ? TASKS.map((t) => `${t} ${pct(a.probabilities![t])}`).join(" · ") : ""}</td></tr>
            ))}
          </tbody></table>
        </div>
      </div>
      {status.data && Object.keys(status.data.performance).length > 0 && (
        <div className="card"><h3>Reported performance of this pipeline</h3>
          {Object.entries(status.data.performance).map(([name, per]) => (
            <p key={name} className="small"><b>{name.replace(/_/g, " ")}:</b> {Object.entries(per).map(([t, v]) => `${t} AUC ${v.AUC}`).join("; ")}</p>))}
        </div>)}
    </>
  );
}
