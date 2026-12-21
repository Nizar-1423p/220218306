import { get } from "../api";
import type { Report, TraceRow } from "../types";
import { Async, label, Pill, Progress, useLoad } from "../ui";
import { useProject } from "./ProjectLayout";

const pct = (v: number | null) => (v === null ? "—" : `${v}%`);

export default function Reports() {
  const { projectId } = useProject();
  const report = useLoad(() => get<Report>(`/projects/${projectId}/report`), [projectId]);
  const trace = useLoad(() => get<TraceRow[]>(`/projects/${projectId}/traceability`), [projectId]);

  return (
    <>
      <Async state={report}>
        {(r) => {
          const q = r.quality;
          const total = q.requirements_total || 1;
          return (
            <>
              <section className="grid cols-4" aria-label="Quality indicators">
                <div className="card stat"><div className="k">Project progress</div><div className="v">{Math.round(r.progress)}%</div></div>
                <div className="card stat"><div className="k">Test pass rate</div><div className="v">{pct(q.pass_rate)}</div></div>
                <div className="card stat"><div className="k">Requirement coverage</div><div className="v">{pct(q.requirement_coverage)}</div></div>
                <div className="card stat"><div className="k">Tests not yet run</div><div className="v">{q.tests_not_run}</div></div>
              </section>
              <section className="grid cols-2">
                <div className="card stack">
                  <h2>Requirements status</h2>
                  <div className="stacked-bar" role="img" aria-label="Requirement status split">
                    <div style={{ width: `${(100 * q.requirements_by_status.verified) / total}%`, background: "var(--good)" }} />
                    <div style={{ width: `${(100 * q.requirements_by_status.failed) / total}%`, background: "var(--bad)" }} />
                    <div style={{ width: `${(100 * q.requirements_by_status.waiting_for_tests) / total}%`, background: "#c98a1a" }} />
                  </div>
                  {(["verified", "failed", "waiting_for_tests"] as const).map((k) => (
                    <div key={k} className="row between"><span>{label(k)}</span><b className="mono">{q.requirements_by_status[k]}</b></div>
                  ))}
                </div>
                <div className="card stack">
                  <h2>Test execution</h2>
                  <div className="row between"><span>Test cases</span><b className="mono">{q.test_cases_total}</b></div>
                  <div className="row between"><span>Latest result: passed</span><b className="mono">{q.tests_passed}</b></div>
                  <div className="row between"><span>Latest result: failed</span><b className="mono">{q.tests_failed}</b></div>
                  <div className="row between"><span>Never executed</span><b className="mono">{q.tests_not_run}</b></div>
                </div>
              </section>
              <section className="card stack">
                <h2>Sprint progress</h2>
                {r.sprints.length === 0 && <div className="muted">No sprints yet.</div>}
                {r.sprints.map((s) => (
                  <div key={s.id}>
                    <div className="row between"><span><b>{s.name}</b> <Pill value={s.status} /></span><span className="muted mono">{s.task_done}/{s.task_total} tasks</span></div>
                    <Progress value={s.task_total ? (100 * s.task_done) / s.task_total : 0} name={`${s.name} progress`} />
                  </div>
                ))}
              </section>
            </>
          );
        }}
      </Async>
      <section className="stack">
        <h2>Traceability: requirement → tests → latest result</h2>
        <Async state={trace}>
          {(rows) =>
            rows.length === 0 ? (
              <div className="state">No requirements yet.</div>
            ) : (
              <div className="table-wrap">
                <table>
                  <thead><tr><th>Requirement</th><th>Status</th><th>Linked tests</th></tr></thead>
                  <tbody>
                    {rows.map((row) => (
                      <tr key={row.requirement_id}>
                        <td><b>REQ-{row.requirement_id}</b> {row.title}</td>
                        <td><Pill value={row.status} /></td>
                        <td>
                          {row.tests.length === 0 ? (
                            <span className="muted">No tests linked</span>
                          ) : (
                            row.tests.map((t) => (
                              <div key={t.id}>TC-{t.id} {t.title} <Pill value={t.last_status} /></div>
                            ))
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )
          }
        </Async>
      </section>
    </>
  );
}
