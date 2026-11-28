import { Link, Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./controllers/auth";
import Layout from "./views/components/Layout";
import DashboardPage from "./views/pages/DashboardPage";
import ExamPage from "./views/pages/ExamPage";
import ExamsPage from "./views/pages/ExamsPage";
import KnowledgePage from "./views/pages/KnowledgePage";
import LandingPage from "./views/pages/LandingPage";
import LoginPage from "./views/pages/LoginPage";
import NewExamPage from "./views/pages/NewExamPage";

function Protected({ children }: { children: JSX.Element }) {
  const { user, loading } = useAuth();
  if (loading) return <p className="muted pad">Loading</p>;
  return user ? children : <Navigate to="/login" replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route element={<Protected><Layout /></Protected>}>
        <Route path="dashboard" element={<DashboardPage />} />
        <Route path="exams" element={<ExamsPage />} />
        <Route path="exams/new" element={<NewExamPage />} />
        <Route path="exams/:id" element={<ExamPage />} />
        <Route path="knowledge" element={<KnowledgePage />} />
        <Route path="*" element={<p>Page not found. <Link to="/dashboard">Go to the dashboard</Link></p>} />
      </Route>
    </Routes>
  );
}