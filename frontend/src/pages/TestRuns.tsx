import { useRef, useState, type FormEvent } from "react";
import { del, get, post, put, upload } from "../api";
import { useAuth } from "../auth";
import { can } from "../permissions";
import type { Attachment, Run, TestCase } from "../types";
import { Async, EmptyState, Field, fmtDateTime, Modal, Pill, useAction, useLoad } from "../ui";
import { useProject } from "./ProjectLayout";

export default function TestRuns() {
  const { user } = useAuth();
  const { projectId } = useProject();
  const canRun = can(user?.role, "test.execute");
  const { run, busy } = useAction();
  const runs = useLoad(() => get<Run[]>(`/projects/${projectId}/test-runs`), [projectId]);
  const cases = useLoad(() => get<TestCase[]>(`/projects/${projectId}/test-cases`), [projectId]);
  const [openRunId, setOpenRunId] = useState<number | null>(null);
  const [creating, setCreating] = useState(false);
  const [name, setName] = useState("");
  const [picked, setPicked] = useState<number[] | null>(null); // null = all
  const [nameErr, setNameErr] = useState("");

  async function create(e: FormEvent) {
    e.preventDefault();
    if (!name.trim()) return setNameErr("Run name is required");
    if (picked !== null && picked.length === 0) return setNameErr("Pick at least one test case");
    setNameErr("");
    let created: Run | null = null;
    const ok = await run(async () => {
      created = await post<Run>(`/projects/${projectId}/test-runs`, { name, test_case_ids: picked });
    }, "Test run started");
    if (ok && created) {
      setCreating(false);
      setName("");
      setPicked(null);
      runs.reload();
      setOpenRunId((created as Run).id);
    }
  }

  const openRun = runs.data?.find((r) => r.id === openRunId) ?? null;

  return (
    <>
      <div className="row between">
        <h2>Test execution</h2>
        {canRun && <button className="btn" onClick={() => setCreating(true)} disabled={cases.data?.length === 0}>New test run</button>}
      </div>
      <Async state={runs}>
        {(list) =>
          list.length === 0 ? (
            <EmptyState>
              No test runs yet.
              {cases.data?.length === 0 ? " Create test cases first." : canRun ? " Start a run to execute your test cases." : ""}
            </EmptyState>
          ) : (
            <div className="table-wrap">
              <table>
                <thead><tr><th>Run</th><th>Started</th><th>Passed</th><th>Failed</th><th>Not run</th><th /></tr></thead>
                <tbody>
                  {list.map((r) => {
                    const c = (s: string) => r.executions.filter((e) => e.status === s).length;
                    return (
                      <tr key={r.id}>
                        <td><b>{r.name}</b></td>
                        <td className="muted">{fmtDateTime(r.created_at)}</td>
                        <td className="mono">{c("passed")}</td>
                        <td className="mono">{c("failed")}</td>
                        <td className="mono">{c("not_run")}</td>
                        <td className="actions"><button className="btn ghost small" onClick={() => setOpenRunId(r.id)}>{canRun ? "Execute" : "View"}</button></td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )
        }
      </Async>

      {openRun && <Executor key={openRun.id} projectId={projectId} runData={openRun} cases={cases.data ?? []} canRun={canRun} onChanged={runs.reload} onClose={() => setOpenRunId(null)} />}

      {creating && (
        <Modal title="New test run" onClose={() => setCreating(false)}>
          <form onSubmit={create} noValidate className="stack">
            <Field label="Run name" error={nameErr}>{(p) => <input {...p} value={name} onChange={(e) => setName(e.target.value)} placeholder="Sprint 4 regression" />}</Field>
            <fieldset style={{ border: "1px solid var(--line)", borderRadius: 8 }}>
              <legend>Test cases</legend>
              <label style={{ display: "flex", gap: 8, alignItems: "center" }}>
                <input type="checkbox" style={{ width: "auto" }} checked={picked === null} onChange={(e) => setPicked(e.target.checked ? null : [])} />
                All test cases ({cases.data?.length ?? 0})
              </label>
              {picked !== null &&
                cases.data?.map((c) => (
                  <label key={c.id} style={{ display: "flex", gap: 8, alignItems: "center", padding: "4px 0" }}>
                    <input type="checkbox" style={{ width: "auto" }} checked={picked.includes(c.id)} onChange={(e) => setPicked(e.target.checked ? [...picked, c.id] : picked.filter((x) => x !== c.id))} />
                    TC-{c.id} {c.title}
                  </label>
                ))}
            </fieldset>
            <div className="form-actions">
              <button type="button" className="btn ghost" onClick={() => setCreating(false)}>Cancel</button>
              <button className="btn" disabled={busy}>Start run</button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}

const fmtSize = (n: number) => (n < 1024 ? `${n} B` : n < 1024 * 1024 ? `${Math.round(n / 1024)} KB` : `${(n / 1024 / 1024).toFixed(1)} MB`);

/** Evidence files (screenshot, PDF, log) for one test result. Only QA can add or remove them. */
function Evidence({ projectId, runId, caseId, canRun }: { projectId: number; runId: number; caseId: number; canRun: boolean }) {
  const base = `/projects/${projectId}/test-runs/${runId}/executions/${caseId}/attachments`;
  const list = useLoad(() => get<Attachment[]>(base), [base]);
  const { run, busy } = useAction();
  const input = useRef<HTMLInputElement>(null);

  async function onPick(file: File | undefined) {
    if (!file) return;
    if (await run(() => upload(base, file), "File attached")) list.reload();
    if (input.current) input.current.value = "";
  }

  return (
    <section aria-label="Evidence files" className="stack">
      <h3>Evidence</h3>
      <div className="muted">Screenshots, PDFs or text logs that prove the result. Up to 5 files, 2 MB each.</div>
      {list.data && list.data.length === 0 && <div className="muted">No files attached yet.</div>}
      {list.data?.map((a) => (
        <div key={a.id} className="row between">
          <a href={`/api/projects/${projectId}/attachments/${a.id}`} download={a.filename}>{a.filename}</a>
          <span className="row">
            <span className="muted mono">{fmtSize(a.size)}</span>
            {canRun && <button type="button" className="btn ghost small" disabled={busy} aria-label={`Remove ${a.filename}`} onClick={async () => { if (await run(() => del(`/projects/${projectId}/attachments/${a.id}`), "File removed")) list.reload(); }}>Remove</button>}
          </span>
        </div>
      ))}
      {canRun && (
        <div>
          <label htmlFor={`evidence-${caseId}`} className="sr-only">Attach an evidence file</label>
          <input ref={input} id={`evidence-${caseId}`} type="file" accept="image/png,image/jpeg,image/gif,application/pdf,text/plain" disabled={busy} onChange={(e) => onPick(e.target.files?.[0])} />
        </div>
      )}
    </section>
  );
}

function Executor({ projectId, runData, cases, canRun, onChanged, onClose }: { projectId: number; runData: Run; cases: TestCase[]; canRun: boolean; onChanged: () => void; onClose: () => void }) {
  const { run, busy } = useAction();
  const [selectedId, setSelectedId] = useState<number>(runData.executions[0]?.test_case_id ?? 0);
  const [actual, setActual] = useState("");
  const [stepStatus, setStepStatus] = useState<Record<number, "passed" | "failed">>({});
  const [err, setErr] = useState("");
  const byId = (id: number) => cases.find((c) => c.id === id);
  const selected = byId(selectedId);
  const exec = runData.executions.find((e) => e.test_case_id === selectedId);
  const done = runData.executions.filter((e) => e.status !== "not_run").length;
  const hasSteps = (selected?.steps.length ?? 0) > 0;
  // The test result is derived from the steps: any failed step fails the test, all passed steps pass it.
  const anyFailed = Object.values(stepStatus).includes("failed");

  const reset = () => { setActual(""); setStepStatus({}); setErr(""); };

  async function record(direct?: "passed" | "failed") {
    if (!selected) return;
    let body: Record<string, unknown>;
    if (hasSteps) {
      const missing = selected.steps.filter((s) => !stepStatus[s.id]);
      if (missing.length) return setErr(`Mark every step as passed or failed (${missing.length} left)`);
      if (anyFailed && !actual.trim()) return setErr("Describe what actually happened before saving a failed test");
      body = { step_results: selected.steps.map((s) => ({ step_id: s.id, status: stepStatus[s.id] })), actual_result: actual };
    } else {
      if (direct === "failed" && !actual.trim()) return setErr("Describe what actually happened before marking a test as failed");
      body = { status: direct, actual_result: actual };
    }
    setErr("");
    if (await run(() => put(`/projects/${projectId}/test-runs/${runData.id}/executions/${selectedId}`, body), "Result saved")) {
      reset();
      onChanged();
    }
  }

  return (
    <Modal title={`${runData.name} · ${done} of ${runData.executions.length} executed`} onClose={onClose}>
      <div className="exec">
        <div className="list" role="list" aria-label="Test cases in this run">
          {runData.executions.map((e) => (
            <button key={e.id} role="listitem" className={`case-item ${e.test_case_id === selectedId ? "selected" : ""}`} onClick={() => { setSelectedId(e.test_case_id); reset(); }}>
              <span>TC-{e.test_case_id} {byId(e.test_case_id)?.title}</span>
              <Pill value={e.status} />
            </button>
          ))}
        </div>
        {selected && exec && (
          <div className="detail stack">
            <div>
              <div className="muted">TC-{selected.id}{selected.requirement_ids.length ? ` · Covers ${selected.requirement_ids.map((r) => `REQ-${r}`).join(", ")}` : ""}</div>
              <h2>{selected.title}</h2>
              {selected.preconditions && <div className="muted">Precondition: {selected.preconditions}</div>}
            </div>
            {hasSteps && (
              <ol className="steps">
                {selected.steps.map((s) => {
                  const saved = exec.step_results.find((r) => r.step_id === s.id)?.status;
                  return (
                    <li key={s.id}>
                      <b>{s.action}</b>
                      {s.expected && <div className="muted">Expected: {s.expected}</div>}
                      {saved && <div>Last result: <Pill value={saved} /></div>}
                      {canRun && (
                        <div className="row" role="group" aria-label={`Result of step ${s.position}`}>
                          <button type="button" className={`btn small ${stepStatus[s.id] === "passed" ? "good" : "ghost"}`} aria-pressed={stepStatus[s.id] === "passed"} onClick={() => setStepStatus({ ...stepStatus, [s.id]: "passed" })}>Step passed</button>
                          <button type="button" className={`btn small ${stepStatus[s.id] === "failed" ? "bad" : "ghost"}`} aria-pressed={stepStatus[s.id] === "failed"} onClick={() => setStepStatus({ ...stepStatus, [s.id]: "failed" })}>Step failed</button>
                        </div>
                      )}
                    </li>
                  );
                })}
              </ol>
            )}
            {exec.status !== "not_run" && <div>Test result in this run: <Pill value={exec.status} />{exec.actual_result && <> — {exec.actual_result}</>}</div>}
            <Evidence key={selected.id} projectId={projectId} runId={runData.id} caseId={selected.id} canRun={canRun} />
            {canRun ? (
              <>
                <Field label="Actual result" error={err}>{(p) => <textarea {...p} rows={3} value={actual} onChange={(e) => setActual(e.target.value)} placeholder="Describe what happened" />}</Field>
                {hasSteps ? (
                  <div className="row">
                    <button className="btn" disabled={busy} onClick={() => record()}>Save result</button>
                    <span className="muted">{Object.keys(stepStatus).length === 0 ? "Result is calculated from the steps" : anyFailed ? "The test will be Failed" : Object.keys(stepStatus).length === selected.steps.length ? "The test will be Passed" : "Mark the remaining steps"}</span>
                  </div>
                ) : (
                  <div className="row">
                    <button className="btn good" disabled={busy} onClick={() => record("passed")}>Mark as passed</button>
                    <button className="btn bad" disabled={busy} onClick={() => record("failed")}>Mark as failed</button>
                  </div>
                )}
              </>
            ) : (
              <div className="muted">Only QA Analysts can record results.</div>
            )}
          </div>
        )}
      </div>
    </Modal>
  );
}
