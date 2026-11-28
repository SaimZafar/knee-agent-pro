import { useState, type FormEvent } from "react";
import { api, ApiError } from "../../controllers/api";
import { useLoad } from "../../controllers/hooks";
import type { KBDoc } from "../../models/types";

export default function KnowledgePage() {
  const docs = useLoad(() => api.kb(), []);
  const [q, setQ] = useState(""), [hits, setHits] = useState<KBDoc[] | null>(null), [err, setErr] = useState("");
  async function search(e: FormEvent) {
    e.preventDefault(); setErr("");
    if (!q.trim()) { setHits(null); return; }
    try { setHits(await api.kbSearch(q)); } catch (x) { setErr(x instanceof ApiError ? x.message : String(x)); }
  }
  const list = hits ?? docs.data ?? [];
  return (
    <>
      <h2>Knowledge base</h2>
      <p className="muted">The notes the agent may cite as <span className="cite">kb:id</span>. It does not state medical facts that are not in a retrieved note.</p>
      <form className="row" onSubmit={search}><input className="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search the notes, e.g. how to read contribution maps" aria-label="Search notes" /><button>Search</button></form>
      {(err || docs.error) && <div className="error">{err || docs.error}</div>}
      {hits && hits.length === 0 && <p className="muted">No notes match.</p>}
      {list.map((d) => (
        <div className="card" key={d.id}><div className="row between"><h3>{d.title}</h3><span className="cite">kb:{d.id}</span></div>
          <p style={{ whiteSpace: "pre-wrap" }}>{d.text}</p><div className="small muted">Source: {d.source}{d.score != null && ` · relevance ${d.score}`}</div></div>))}
    </>
  );
}
