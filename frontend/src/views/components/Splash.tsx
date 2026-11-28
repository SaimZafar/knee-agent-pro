import { useEffect, useState } from "react";

const KEY = "knee_splash_seen";

/** Show the splash once per browser session, and never to people who asked for reduced motion. */
function shouldShow(): boolean {
  try {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return false;
    return sessionStorage.getItem(KEY) !== "1";
  } catch {
    return true;
  }
}

export default function Splash() {
  const [phase, setPhase] = useState<"show" | "out" | "gone">(() => (shouldShow() ? "show" : "gone"));

  useEffect(() => {
    if (phase === "gone") return;
    const fade = window.setTimeout(() => setPhase("out"), 2000);
    const done = window.setTimeout(() => {
      setPhase("gone");
      try { sessionStorage.setItem(KEY, "1"); } catch { /* storage unavailable: the splash may play again, that is fine */ }
    }, 2500);
    return () => { window.clearTimeout(fade); window.clearTimeout(done); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  if (phase === "gone") return null;
  return (
    <div className={`splash${phase === "out" ? " out" : ""}`} role="status" aria-label="Loading" onClick={() => setPhase("out")}>
      <div className="splash-inner">
        <div className="splash-name">Knee MRI Evidence Agent</div>
        <div className="splash-ruler"><div className="splash-fill" /><div className="splash-thr" /></div>
        <div className="splash-note">Research prototype. Not a medical device.</div>
      </div>
    </div>
  );
}