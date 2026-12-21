import { Link } from "react-router-dom";
import { get } from "../api";
import { useAuth } from "../auth";
import type { Dashboard as Data } from "../types";
import { Async, fmtDateTime, label, Progress, useLoad } from "../ui";

export default function Dashboard() {
  const { user } = useAuth();
  const state = useLoad(() => get<Data>("/dashboard"), []);
  return (
    <>
      <div className="page-head">
        <div>
          <h1>Dashboard</h1>
          <div className="sub">Overview of the projects you are a member of, {user?.name}</div>
        </div>
      </div>
      <Async state={state}>
        {(d) => {
          const total = d.requirements_total || 1;
          const s = d.requirements_by_status;
          return (
            <>
              <section className="grid cols-4" aria-label="Statistics">
                <div className="card stat"><div className="k">Active projects</div><div className="v">{d.active_projects}</div></div>
                <div className="card stat"><div className="k">Requirements</div><div className="v">{d.requirements_total}</div></div>
                <div className="card stat"><div className="k">Tests executed</div><div className="v">{d.tests_executed}</div></div>
                <div className="card stat">
                  <div className="k">Pass rate</div>
                  <div className="v" style={{ color: "var(--good)" }}>{d.pass_rate === null ? "—" : `${d.pass_rate}%`}</div>
                </div>
              </section>
              <section className="grid cols-32">
                <div className="card stack">
                  <h2>Project progress</h2>
                  {d.projects.length === 0 && <div className="muted">No projects yet. <Link to="/projects">Go to Projects</Link></div>}
                  {d.projects.map((p) => (
                    <div key={p.id}>
                      <div className="row between">
                        <Link to={`/projects/${p.id}`}><b>{p.name}</b></Link>
                        <span className="muted mono">{Math.round(p.progress)}%</span>
                      </div>
                      <Progress value={p.progress} name={`${p.name} progress`} />
                    </div>
                  ))}
                </div>
                <div className="card stack">
                  <h2>Requirement status</h2>
                  <div className="stacked-bar" role="img" aria-label={`${s.verified} verified, ${s.failed} failed, ${s.waiting_for_tests} waiting`}>
                    <div style={{ width: `${(100 * s.verified) / total}%`, background: "var(--good)" }} />
                    <div style={{ width: `${(100 * s.failed) / total}%`, background: "var(--bad)" }} />
                    <div style={{ width: `${(100 * s.waiting_for_tests) / total}%`, background: "#c98a1a" }} />
                  </div>
                  {(["verified", "failed", "waiting_for_tests"] as const).map((k) => (
                    <div key={k} className="row between"><span>{label(k)}</span><b className="mono">{s[k]}</b></div>
                  ))}
                </div>
              </section>
              <section className="card">
                <h2>Recent activity</h2>
                {d.recent_activity.length === 0 && <div className="muted">Nothing has happened yet.</div>}
                {d.recent_activity.map((a) => (
                  <div key={a.id} className="row between" style={{ padding: "8px 0", borderBottom: "1px solid #eef1f6" }}>
                    <span>{a.message}</span>
                    <span className="muted">{fmtDateTime(a.created_at)}</span>
                  </div>
                ))}
              </section>
            </>
          );
        }}
      </Async>
    </>
  );
}
