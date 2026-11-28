import { useCallback, useEffect, useRef, useState } from "react";
import type { Analysis } from "../models/types";
import { api, ApiError } from "./api";

/** Runs an async loader on mount / when deps change and exposes loading, error and reload. */
export function useLoad<T>(loader: () => Promise<T>, deps: unknown[]) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const seq = useRef(0);
  const reload = useCallback(async () => {
    const mine = ++seq.current;
    try { const d = await loader(); if (mine === seq.current) { setData(d); setError(""); } }
    catch (e) { if (mine === seq.current) setError(e instanceof ApiError ? e.message : String(e)); }
    finally { if (mine === seq.current) setLoading(false); }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  useEffect(() => { setLoading(true); reload(); }, [reload]);
  return { data, setData, error, loading, reload };
}

/** Polls an analysis until it is done or failed. Returns the latest snapshot. */
export function useAnalysisPolling(id: number | null, onFinished?: (a: Analysis) => void) {
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const done = useRef(onFinished); done.current = onFinished;
  useEffect(() => {
    if (id == null) { setAnalysis(null); return; }
    let stop = false, timer: number;
    const tick = async () => {
      try {
        const a = await api.analysis(id);
        if (stop) return;
        setAnalysis(a);
        if (a.status === "done" || a.status === "failed") { done.current?.(a); return; }
      } catch { /* keep polling */ }
      timer = window.setTimeout(tick, 900);
    };
    tick();
    return () => { stop = true; window.clearTimeout(timer); };
  }, [id]);
  return analysis;
}
