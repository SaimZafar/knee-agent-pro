import { PLANES, TASKS, TASK_LABEL, type EngineResult, type Plane, type Task } from "../../models/types";
import SliceImg from "./SliceImg";

function Bars({ values, onPick }: { values: number[]; onPick: (i: number) => void }) {
  const max = Math.max(0.01, ...values.map(Math.abs)), h = 44, w = 12;
  return (
    <svg className="bars" viewBox={`0 0 ${values.length * w} ${h * 2}`} preserveAspectRatio="none" role="img" aria-label="Slice contributions">
      <line x1="0" x2={values.length * w} y1={h} y2={h} stroke="#9aa4b2" strokeWidth="0.5" />
      {values.map((v, i) => { const bh = (Math.abs(v) / max) * (h - 2); return (
        <rect key={i} x={i * w + 1} y={v >= 0 ? h - bh : h} width={w - 2} height={Math.max(bh, 0.5)} fill={v >= 0 ? "#c0392b" : "#2e6fb7"} style={{ cursor: "pointer" }} onClick={() => onPick(i)}>
          <title>{`slice position ${i + 1}: ${v >= 0 ? "+" : ""}${v.toFixed(3)}`}</title>
        </rect>); })}
    </svg>
  );
}

interface Props { examId: number; result: EngineResult; task: Task; onTask: (t: Task) => void; onJump: (plane: Plane, slice: number) => void }

export default function EvidencePanel({ examId, result, task, onTask, onJump }: Props) {
  return (
    <div className="card">
      <div className="row between wrap">
        <h3>Evidence slices</h3>
        <div className="tabs">{TASKS.map((t) => <button key={t} className={t === task ? "active" : ""} onClick={() => onTask(t)}>{TASK_LABEL[t]}</button>)}</div>
      </div>
      <p className="small muted">Contribution of each sampled slice to the model score for “{TASK_LABEL[task]}” (logit units; red pushes towards positive, blue away). It describes the model score, not anatomy. Click a slice to open it in the viewer.</p>
      {PLANES.map((p) => {
        const c = result.contributions[task][p], order = c.map((v, i) => [v, i] as const).sort((a, b) => b[0] - a[0]).slice(0, 4);
        return (
          <div key={p} className="evrow">
            <div className="evname">{p}</div>
            <div className="thumbs">
              {order.map(([v, i]) => (
                <button key={i} className={`thumb ${v > 0 ? "pos" : "neg"}`} onClick={() => onJump(p, result.slices_used[p][i])} title={`${p} slice ${result.slices_used[p][i]}`}>
                  <SliceImg examId={examId} plane={p} index={result.slices_used[p][i]} size={160} />
                  <span>#{result.slices_used[p][i]} · {v >= 0 ? "+" : ""}{v.toFixed(2)}</span>
                </button>
              ))}
            </div>
            <Bars values={c} onPick={(i) => onJump(p, result.slices_used[p][i])} />
          </div>
        );
      })}
      <div className="small muted">Bias term: {result.contribution_bias[task] >= 0 ? "+" : ""}{result.contribution_bias[task].toFixed(2)} · mean logit {result.mean_logit[task].toFixed(2)}</div>
    </div>
  );
}
