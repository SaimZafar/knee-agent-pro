import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { api, ApiError } from "../../controllers/api";
import { PLANES, TASKS, TASK_LABEL, type Plane, type Task } from "../../models/types";

export default function NewExamPage() {
  const nav = useNavigate();
  const [title, setTitle] = useState(""), [patientRef, setPatientRef] = useState(""), [notes, setNotes] = useState("");
  const [files, setFiles] = useState<Partial<Record<Plane, File[]>>>({});
  const [ref, setRef] = useState<Record<Task, string>>({ abnormal: "", acl: "", meniscus: "" });
  const [busy, setBusy] = useState(false), [err, setErr] = useState("");

  async function submit(e: FormEvent) {
    e.preventDefault(); setErr("");
    const ok = (n: string) => /\.(npy|jpe?g|png)$/i.test(n);
    const bad = PLANES.find((p) => !files[p]?.length || !files[p]!.every((x) => ok(x.name)));
    if (bad) { setErr(`Choose a .npy file or JPG/PNG image(s) for the ${bad} plane.`); return; }
    const f = new FormData();
    f.set("title", title); f.set("patient_ref", patientRef); f.set("notes", notes);
    PLANES.forEach((p) => files[p]!.forEach((x) => f.append(p, x)));
    TASKS.forEach((t) => f.set(`ref_${t}`, ref[t]));
    setBusy(true);
    try { const ex = await api.createExam(f); nav(`/exams/${ex.id}`); }
    catch (x) { setErr(x instanceof ApiError ? x.message : String(x)); setBusy(false); }
  }

  async function sample() {
    setBusy(true); setErr("");
    try { const ex = await api.sampleExam(title || undefined); nav(`/exams/${ex.id}`); } catch (x) { setErr(x instanceof ApiError ? x.message : String(x)); setBusy(false); }
  }

  return (
    <>
      <h2>New exam</h2>
      <form className="card stack narrow" onSubmit={submit}>
        <label>Title<input value={title} onChange={(e) => setTitle(e.target.value)} required maxLength={200} placeholder="e.g. Exam 1130" /></label>
        <label>Patient reference <span className="muted small">(anonymised ID only, never a name)</span><input value={patientRef} onChange={(e) => setPatientRef(e.target.value)} maxLength={120} /></label>
        <label>Notes<textarea value={notes} onChange={(e) => setNotes(e.target.value)} rows={2} /></label>
        <fieldset><legend>Images per plane (JPG, JPEG, PNG; several = slices in file-name order) or one .npy volume</legend>
          {PLANES.map((p) => <label key={p}>{p}<input type="file" multiple accept=".npy,.jpg,.jpeg,.png,image/jpeg,image/png" onChange={(e) => setFiles((f) => ({ ...f, [p]: Array.from(e.target.files ?? []) }))} /></label>)}
        </fieldset>
        <fieldset><legend>Reference labels <span className="muted small">(optional, to compare with the model)</span></legend>
          <div className="row wrap">{TASKS.map((t) => (
            <label key={t}>{TASK_LABEL[t]}<select value={ref[t]} onChange={(e) => setRef((r) => ({ ...r, [t]: e.target.value }))}><option value="">unknown</option><option value="true">positive</option><option value="false">negative</option></select></label>))}</div>
        </fieldset>
        {err && <div className="error">{err}</div>}
        <div className="row"><button className="primary" disabled={busy}>{busy ? "Uploading" : "Upload exam"}</button><button type="button" onClick={sample} disabled={busy}>Use synthetic sample instead</button></div>
        <p className="small muted">No data at hand? The synthetic sample generates knee-like volumes on the server. They are not real MRI.</p>
      </form>
    </>
  );
}
