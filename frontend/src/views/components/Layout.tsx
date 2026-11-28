import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { api } from "../../controllers/api";
import { useAuth } from "../../controllers/auth";
import { useLoad } from "../../controllers/hooks";

export default function Layout() {
  const { user, logout } = useAuth();
  const nav = useNavigate();
  const status = useLoad(() => api.status(), []);
  const s = status.data;
  return (
    <div className="app">
      <header className="topbar">
        <NavLink to="/dashboard" className="brand">Knee MRI Evidence Agent</NavLink>
        <nav>
          <NavLink to="/dashboard">Dashboard</NavLink>
          <NavLink to="/exams">Exams</NavLink>
          <NavLink to="/exams/new">New exam</NavLink>
          <NavLink to="/knowledge">Knowledge base</NavLink>
        </nav>
        <div className="spacer" />
        {s && <span className={`pill ${s.demo ? "warn" : "ok"}`} title={`Backend: ${s.backend}, folds: ${s.folds.join(",")}, DB: ${s.database}`}>{s.demo ? "DEMO models" : `Models: ${s.backend}`}</span>}
        {s && <span className={`pill ${s.llm_configured ? "ok" : ""}`} title={s.llm_model ?? "Template reports and rule-based chat"}>{s.llm_configured ? "LLM on" : "LLM off"}</span>}
        <span className="muted">{user?.name}</span>
        <button className="link" onClick={() => { logout(); nav("/"); }}>Sign out</button>
      </header>
      <div className="banner">Research prototype. Not a medical device. Not for diagnosis or treatment decisions. A qualified radiologist must review any real exam.</div>
      <main><Outlet /></main>
    </div>
  );
}