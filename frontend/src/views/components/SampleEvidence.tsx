/** Static illustration with made-up sample values: it shows what the evidence panel looks like, it is not model output. */
const SAMPLE_BARS = [-0.22, -0.31, -0.12, 0.04, -0.28, 0.12, 0.1, -0.06, 0.62, 0.14, -0.1, 0.05, -0.18, -0.34, 0.08, -0.4];

export default function SampleEvidence() {
  const max = 0.7, h = 40, w = 14;
  return (
    <div className="land-sample" role="img" aria-label="Illustration: a probability bar with a threshold marker and a bar chart of slice contributions, using sample numbers">
      <div className="land-sample-head">
        <span>ACL tear</span>
        <span className="tag warn">uncertain</span>
      </div>
      <div className="land-sample-num">36.2%</div>
      <div className="meter"><div className="fill" style={{ width: "36.2%" }} /><div className="thr" style={{ left: "37%" }} /></div>
      <div className="small muted">threshold 0.37 · call at threshold: negative</div>
      <svg className="land-sample-bars" viewBox={`0 0 ${SAMPLE_BARS.length * w} ${h * 2}`} preserveAspectRatio="none" aria-hidden="true">
        <line x1="0" x2={SAMPLE_BARS.length * w} y1={h} y2={h} stroke="#6c7680" strokeWidth="0.5" />
        {SAMPLE_BARS.map((v, i) => {
          const bh = (Math.abs(v) / max) * (h - 2);
          return <rect key={i} x={i * w + 1} y={v >= 0 ? h - bh : h} width={w - 2} height={Math.max(bh, 0.5)} fill={v >= 0 ? "#e5604f" : "#5b9be0"} />;
        })}
      </svg>
      <div className="small muted">Each bar is one slice: red pushes the score up, blue pushes it down. Sample numbers for illustration.</div>
    </div>
  );
}