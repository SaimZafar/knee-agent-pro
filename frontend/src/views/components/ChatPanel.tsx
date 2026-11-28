import { useEffect, useRef, useState } from "react";
import type { ChatMessage } from "../../models/types";
import { api, ApiError } from "../../controllers/api";
import { useLoad } from "../../controllers/hooks";
import Markdown from "./Markdown";

const SUGGESTIONS = ["Which slices drove the ACL score?", "How uncertain is the meniscus result?", "What are the probabilities?", "What are the limits of this tool?"];

export default function ChatPanel({ examId, hasAnalysis }: { examId: number; hasAnalysis: boolean }) {
  const history = useLoad(() => api.chatHistory(examId), [examId]);
  const [msgs, setMsgs] = useState<ChatMessage[]>([]);
  const [text, setText] = useState(""), [busy, setBusy] = useState(false), [err, setErr] = useState("");
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => { if (history.data) setMsgs(history.data); }, [history.data]);
  useEffect(() => { end.current?.scrollIntoView({ block: "nearest" }); }, [msgs, busy]);

  async function send(message: string) {
    if (!message.trim() || busy) return;
    setBusy(true); setErr(""); setText("");
    const optimistic: ChatMessage = { id: -Date.now(), role: "user", content: message, source: "", created_at: new Date().toISOString() };
    setMsgs((m) => [...m, optimistic]);
    try {
      const r = await api.chatAsk(examId, message);
      setMsgs((m) => [...m.filter((x) => x.id !== optimistic.id), r.user, r.assistant]);
    } catch (e) { setErr(e instanceof ApiError ? e.message : String(e)); setMsgs((m) => m.filter((x) => x.id !== optimistic.id)); setText(message); }
    finally { setBusy(false); }
  }

  return (
    <div className="card">
      <div className="row between"><h3>Ask about this exam</h3>{msgs.length > 0 && <button className="link" onClick={async () => { await api.chatClear(examId); setMsgs([]); }}>Clear chat</button>}</div>
      {!hasAnalysis && <p className="small muted">Run an analysis first so there is something to ask about.</p>}
      <div className="chat">
        {msgs.length === 0 && <div className="muted small">Try a suggestion below.</div>}
        {msgs.map((m) => (
          <div key={m.id} className={`msg ${m.role}`}>
            <Markdown text={m.content} />
            {m.role === "assistant" && <div className="tiny muted">{m.source === "llm" ? "LLM agent (numbers checked against tool outputs)" : "Answered from stored results (no LLM)"}</div>}
          </div>
        ))}
        {busy && <div className="msg assistant muted">Thinking…</div>}
        <div ref={end} />
      </div>
      <div className="chips">{SUGGESTIONS.map((s) => <button key={s} className="chip" disabled={busy} onClick={() => send(s)}>{s}</button>)}</div>
      {err && <div className="error">{err}</div>}
      <form className="row" onSubmit={(e) => { e.preventDefault(); send(text); }}>
        <input value={text} onChange={(e) => setText(e.target.value)} placeholder="Which slices drove the ACL score?" maxLength={2000} aria-label="Question" />
        <button className="primary" disabled={busy || !text.trim()}>Send</button>
      </form>
    </div>
  );
}
