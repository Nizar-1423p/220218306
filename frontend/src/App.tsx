import { Navigate, NavLink, Outlet, Route, Routes } from "react-router-dom";
import { useAuth } from "./auth";
import { can, ROLE_LABEL } from "./permissions";
import Dashboard from "./pages/Dashboard";
import Login from "./pages/Login";
import ProjectLayout from "./pages/ProjectLayout";
import Overview from "./pages/Overview";
import Projects from "./pages/Projects";
import Reports from "./pages/Reports";
import Requirements from "./pages/Requirements";
import Sprints from "./pages/Sprints";
import TestCases from "./pages/TestCases";
import TestRuns from "./pages/TestRuns";
import Users from "./pages/Users";

function Logo() {
  return (
    <svg width="28" height="28" viewBox="0 0 28 28" aria-hidden="true">
      <rect width="28" height="28" rx="10" fill="#0F766E" />
      <path d="M8 15l4 4 8-9" stroke="#FFFFFF" strokeWidth="2.5" fill="none" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function Shell() {
  const { user, loading, logout } = useAuth();
  if (loading) return <div className="state" role="status">Loading…</div>;
  if (!user) return <Navigate to="/login" replace />;
  return (
    <div className="app">
      <header className="topbar">
        <NavLink to="/" className="brand">
          <Logo /> SprintProof
        </NavLink>
        <nav className="nav" aria-label="Main">
          <NavLink to="/" end>Dashboard</NavLink>
          <NavLink to="/projects">Projects</NavLink>
          {can(user.role, "user.manage") && <NavLink to="/users">Users and roles</NavLink>}
        </nav>
        <div className="me">
          <span className="me-name">{user.name}</span>
          <span className="pill role">{ROLE_LABEL[user.role]}</span>
          <button className="btn ghost small" onClick={logout}>Sign out</button>
        </div>
      </header>
      <main className="main">
        <Outlet />
      </main>
    </div>
  );
}

function PmOnly({ children }: { children: React.ReactNode }) {
  const { user } = useAuth();
  return can(user?.role, "user.manage") ? <>{children}</> : <Navigate to="/" replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<Shell />}>
        <Route index element={<Dashboard />} />
        <Route path="projects" element={<Projects />} />
        <Route path="projects/:projectId" element={<ProjectLayout />}>
          <Route index element={<Overview />} />
          <Route path="requirements" element={<Requirements />} />
          <Route path="sprints" element={<Sprints />} />
          <Route path="test-cases" element={<TestCases />} />
          <Route path="test-runs" element={<TestRuns />} />
          <Route path="reports" element={<Reports />} />
        </Route>
        <Route path="users" element={<PmOnly><Users /></PmOnly>} />
        <Route path="*" element={<div className="state">Page not found.</div>} />
      </Route>
    </Routes>
  );
}
