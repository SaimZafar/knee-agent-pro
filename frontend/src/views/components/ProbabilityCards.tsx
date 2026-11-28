import { TASKS, TASK_LABEL, type EngineResult, type Exam } from "../../models/types";

export default function ProbabilityCards({ result, reference }: { result: EngineResult; reference?: Exam["reference_labels"] }) {
  return (
    <div className="cards3">
      {TASKS.map((t) => {
        const p = result.probabilities[t], thr = result.thresholds[t], ref = reference?.[t];
        const call = result.calls_reliable ? (result.calls[t] ? "positive" : "negative") : null;
        return (
          <div className="card" key={t}>
            <div className="row between"><strong>{TASK_LABEL[t]}</strong>{result.uncertain[t] && <span className="tag warn">uncertain</span>}</div>
            <div className="big">{(p * 100).toFixed(1)}%</div>
            <div className="meter" title={`threshold ${thr.toFixed(2)}`}>
              <div className="fill" style={{ width: `${p * 100}%` }} />
              <div className="thr" style={{ left: `${thr * 100}%` }} />
            </div>
            <div className="small muted">threshold {thr.toFixed(2)} · fold spread {result.fold_spread[t].toFixed(2)}</div>
            <div className="small">{call ? <>Call at threshold: <b>{call}</b></> : <span className="muted">Threshold call only in full mode</span>}</div>
            {ref !== undefined && <div className="small muted">Reference label: {ref ? "positive" : "negative"}{call ? (ref === result.calls[t] ? " (agrees)" : " (differs)") : ""}</div>}
            <div className="dots" title="Per-fold probabilities">{result.fold_probabilities[t].map((f, i) => <span key={i} style={{ left: `${f * 100}%` }} />)}</div>
          </div>
        );
      })}
    </div>
  );
}
