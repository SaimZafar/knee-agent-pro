import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, ApiError } from "../../controllers/api";
import { useLoad } from "../../controllers/hooks";
import { TASKS } from "../../models/types";

export default function ExamsPage() {
  const [q, setQ] = useState(""), [debounced, setDebounced] = useState("");
  useEffect(() => { const t = setTimeout(() => setDebounced(q), 250); return () => clearTimeout(t); }, [q]);
  const exams = useLoad(() => api.exams(debounced), [debounced]);
  const [err, setErr] = useState("");

  async function remove(id: number, title: string) {
    if (!confirm(`Delete “${title}” with all its analyses and chat?`)) return;
    try { await api.deleteExam(id); exams.reload(); } catch (e) { setErr(e instanceof ApiError ? e.message : String(e)); }
  }

  return (
    <>
      <div className="row between wrap"><h2>Exams</h2><Link className="button primary" to="/exams/new">New exam</Link></div>
      <input className="search" placeholder="Search title, patient reference or notes" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search exams" />
      {(err || exams.error) && <div className="error">{err || exams.error}</div>}
      {exams.loading ? <p className="muted">Loading</p> : exams.data?.length === 0 ? <p className="muted">{debounced ? "No exams match your search." : "No exams yet. Upload one or create a synthetic sample from the dashboard."}</p> : (
        <div className="card"><table className="table">
          <thead><tr><th>Title</th><th>Patient ref</th><th>Created</th><th>Latest analysis</th><th /></tr></thead>
          <tbody>{exams.data?.map((e) => (
            <tr key={e.id}>
              <td><Link to={`/exams/${e.id}`}>{e.title}</Link> {e.source === "sample" && <span className="tag">synthetic</span>}</td>
              <td>{e.patient_ref || "–"}</td><td className="small">{new Date(e.created_at + "Z").toLocaleString()}</td>
              <td className="small">{e.latest?.probabilities ? <>{e.latest.mode}: {TASKS.map((t) => `${t} ${(e.latest!.probabilities![t] * 100).toFixed(0)}%`).join(" · ")}{e.latest.uncertain && Object.values(e.latest.uncertain).some(Boolean) && <span className="tag warn">uncertain</span>}</> : e.latest ? e.latest.status : <span className="muted">not analysed</span>}</td>
              <td><button className="link danger" onClick={() => remove(e.id, e.title)}>Delete</button></td>
            </tr>))}</tbody>
        </table></div>)}
    </>
  );
}
