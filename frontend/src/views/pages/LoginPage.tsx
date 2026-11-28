import { useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate, useSearchParams } from "react-router-dom";
import { ApiError } from "../../controllers/api";
import { useAuth } from "../../controllers/auth";
import SampleEvidence from "../components/SampleEvidence";

export default function LoginPage() {
  const { user, login, register } = useAuth();
  const nav = useNavigate();
  const [params] = useSearchParams();
  const demo = params.get("demo") === "1";
  const [mode, setMode] = useState<"login" | "register">(params.get("mode") === "register" ? "register" : "login");
  const [name, setName] = useState(""), [email, setEmail] = useState(demo ? "demo@knee.ai" : ""), [password, setPassword] = useState(demo ? "demo1234" : "");
  const [err, setErr] = useState(""), [busy, setBusy] = useState(false);
  if (user) return <Navigate to="/dashboard" replace />;

  async function submit(e: FormEvent) {
    e.preventDefault(); setBusy(true); setErr("");
    try { if (mode === "login") await login(email, password); else await register(name, email, password); nav("/dashboard"); }
    catch (x) { setErr(x instanceof ApiError ? x.message : String(x)); }
    finally { setBusy(false); }
  }

  return (
    <div className="login">
      <aside className="login-aside">
        <Link to="/" className="login-back">Back to the overview</Link>
        <div className="login-aside-body">
          <h1>Knee MRI Evidence Agent</h1>
          <p className="login-lead">Upload a knee MRI exam, get probabilities for abnormal, ACL tear and meniscal tear, see which slices drove each score, and ask follow-up questions.</p>
          <SampleEvidence />
        </div>
        <p className="login-note">Research prototype. Not a medical device. Not for diagnosis or treatment decisions.</p>
      </aside>

      <div className="login-main">
        <div className="login-card">
          <h2>{mode === "login" ? "Sign in" : "Create your account"}</h2>
          <div className="tabs">
            <button type="button" className={mode === "login" ? "active" : ""} onClick={() => setMode("login")}>Sign in</button>
            <button type="button" className={mode === "register" ? "active" : ""} onClick={() => setMode("register")}>Create account</button>
          </div>
          <form onSubmit={submit} className="stack">
            {mode === "register" && <label>Name<input value={name} onChange={(e) => setName(e.target.value)} required autoComplete="name" /></label>}
            <label>Email<input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" /></label>
            <label>Password<input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={6} autoComplete={mode === "login" ? "current-password" : "new-password"} /></label>
            {err && <div className="error">{err}</div>}
            <button className="primary" disabled={busy}>{busy ? "Please wait" : mode === "login" ? "Sign in" : "Create account"}</button>
          </form>
          <div className="login-demo">
            <span className="small muted">Want to look around first?</span>
            <button type="button" className="link" onClick={() => { setMode("login"); setEmail("demo@knee.ai"); setPassword("demo1234"); }}>Fill in the demo account</button>
          </div>
        </div>
      </div>
    </div>
  );
}