import { PLANES, type Plane } from "../../models/types";
import SliceImg from "./SliceImg";

interface Props {
  examId: number; nSlices: Record<Plane, number>; plane: Plane; index: number; onChange: (plane: Plane, index: number) => void;
  used?: number[]; contribution?: Record<number, number>; taskLabel?: string;
}

export default function SliceViewer({ examId, nSlices, plane, index, onChange, used = [], contribution = {}, taskLabel }: Props) {
  const n = nSlices[plane];
  const c = contribution[index];
  return (
    <div className="card viewer">
      <div className="tabs">{PLANES.map((p) => <button key={p} className={p === plane ? "active" : ""} onClick={() => onChange(p, Math.min(index, nSlices[p] - 1))}>{p}</button>)}</div>
      <SliceImg examId={examId} plane={plane} index={index} size={512} className="slice" />
      <div className="row">
        <button onClick={() => onChange(plane, Math.max(0, index - 1))} aria-label="Previous slice">‹</button>
        <div className="sliderwrap">
          <input type="range" min={0} max={n - 1} value={index} onChange={(e) => onChange(plane, Number(e.target.value))} aria-label="Slice" />
          <div className="marks">{used.map((s) => <i key={s} style={{ left: `${(s / Math.max(1, n - 1)) * 100}%` }} className={contribution[s] > 0 ? "pos" : contribution[s] < 0 ? "neg" : ""} />)}</div>
        </div>
        <button onClick={() => onChange(plane, Math.min(n - 1, index + 1))} aria-label="Next slice">›</button>
      </div>
      <div className="small muted">
        Slice {index + 1} / {n}
        {used.includes(index) ? <> · used by the model{c !== undefined && taskLabel ? <> · contribution to {taskLabel}: <b>{c >= 0 ? "+" : ""}{c.toFixed(2)}</b></> : null}</> : used.length ? " · not sampled by the model" : ""}
      </div>
    </div>
  );
}
