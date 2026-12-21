import { useState, type FormEvent } from "react";
import { del, get, post, put } from "../api";
import { useAuth } from "../auth";
import { can } from "../permissions";
import type { History, Requirement, TestCase } from "../types";
import { Async, EmptyState, Field, fmtDateTime, Modal, Pill, useAction, useLoad } from "../ui";
import { useProject } from "./ProjectLayout";

interface Draft {
  id: number | null;
  title: string;
  scenario: string;
  preconditions: string;
  expected_result: string;
  steps: { action: string; expected: string }[];
  requirement_ids: number[];
}
const blank: Draft = { id: null, title: "", scenario: "", preconditions: "", expected_result: "", steps: [{ action: "", expected: "" }], requirement_ids: [] };

export default function TestCases() {
  const { user } = useAuth();
  const { projectId } = useProject();
  const canWrite = can(user?.role, "testcase.write");
  const { run, busy } = useAction();
  const cases = useLoad(() => get<TestCase[]>(`/projects/${projectId}/test-cases`), [projectId]);
  const reqs = useLoad(() => get<Requirement[]>(`/projects/${projectId}/requirements`), [projectId]);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [history, setHistory] = useState<{ title: string; rows: History[] } | null>(null);

  async function save(e: FormEvent) {
    e.preventDefault();
    if (!draft) return;
    const errs: Record<string, string> = {};
    if (!draft.title.trim()) errs.title = "Title is required";
    const steps = draft.steps.filter((s) => s.action.trim() || s.expected.trim());
    if (steps.some((s) => !s.action.trim())) errs.steps = "Every step needs an action";
    setErrors(errs);
    if (Object.keys(errs).length) return;
    const { id, ...rest } = draft;
    const body = { ...rest, steps };
    const base = `/projects/${projectId}/test-cases`;
    if (await run(() => (id ? put(`${base}/${id}`, body) : post(base, body)), id ? "Test case updated" : "Test case created")) {
      setDraft(null);
      cases.reload();
    }
  }

  const setStep = (i: number, k: "action" | "expected", v: string) =>
    draft && setDraft({ ...draft, steps: draft.steps.map((s, j) => (j === i ? { ...s, [k]: v } : s)) });

  return (
    <>
      <div className="row between">
        <h2>Test cases</h2>
        {canWrite && <button className="btn" onClick={() => { setErrors({}); setDraft(blank); }}>New test case</button>}
      </div>
      <Async state={cases}>
        {(list) =>
          list.length === 0 ? (
            <EmptyState>No test cases yet.{canWrite ? " Create one and link it to a requirement." : ""}</EmptyState>
          ) : (
            <div className="table-wrap">
              <table>
                <thead><tr><th>ID</th><th>Test case</th><th>Steps</th><th>Requirements</th><th>Last result</th><th /></tr></thead>
                <tbody>
                  {list.map((c) => (
                    <tr key={c.id}>
                      <td><b>TC-{c.id}</b></td>
                      <td>{c.title}<div className="muted">{c.scenario.slice(0, 90)}</div></td>
                      <td className="mono">{c.steps.length}</td>
                      <td>{c.requirement_ids.length ? c.requirement_ids.map((r) => `REQ-${r}`).join(", ") : <span className="muted">None</span>}</td>
                      <td><Pill value={c.last_status} /></td>
                      <td className="actions">
                        <button
                          className="btn ghost small"
                          aria-label={`History of TC-${c.id}`}
                          onClick={async () => setHistory({ title: c.title, rows: await get<History[]>(`/projects/${projectId}/test-cases/${c.id}/history`) })}
                        >
                          History
                        </button>
                        {canWrite && (
                          <>
                            {" "}
                            <button
                              className="btn ghost small"
                              aria-label={`Edit TC-${c.id}`}
                              onClick={() => {
                                setErrors({});
                                setDraft({ id: c.id, title: c.title, scenario: c.scenario, preconditions: c.preconditions, expected_result: c.expected_result, steps: c.steps.length ? c.steps.map((s) => ({ action: s.action, expected: s.expected })) : [{ action: "", expected: "" }], requirement_ids: c.requirement_ids });
                              }}
                            >
                              Edit
                            </button>{" "}
                            <button
                              className="btn ghost small"
                              aria-label={`Copy TC-${c.id}`}
                              onClick={async () => (await run(() => post(`/projects/${projectId}/test-cases/${c.id}/copy`), "Test case copied")) && cases.reload()}
                            >
                              Copy
                            </button>{" "}
                            <button
                              className="btn ghost small"
                              aria-label={`Delete TC-${c.id}`}
                              onClick={async () => {
                                if (!window.confirm(`Delete TC-${c.id}? Its execution history is deleted too.`)) return;
                                if (await run(() => del(`/projects/${projectId}/test-cases/${c.id}`), "Test case deleted")) cases.reload();
                              }}
                            >
                              Delete
                            </button>
                          </>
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

      {draft && (
        <Modal title={draft.id ? `Edit TC-${draft.id}` : "New test case"} onClose={() => setDraft(null)}>
          <form onSubmit={save} noValidate>
            <div className="form-grid">
              <div className="full"><Field label="Title" error={errors.title}>{(p) => <input {...p} value={draft.title} onChange={(e) => setDraft({ ...draft, title: e.target.value })} />}</Field></div>
              <div className="full"><Field label="Scenario">{(p) => <textarea {...p} rows={2} value={draft.scenario} onChange={(e) => setDraft({ ...draft, scenario: e.target.value })} />}</Field></div>
              <Field label="Preconditions">{(p) => <input {...p} value={draft.preconditions} onChange={(e) => setDraft({ ...draft, preconditions: e.target.value })} />}</Field>
              <Field label="Expected result">{(p) => <input {...p} value={draft.expected_result} onChange={(e) => setDraft({ ...draft, expected_result: e.target.value })} />}</Field>
              <fieldset className="full" style={{ border: "1px solid var(--line)", borderRadius: 8 }}>
                <legend>Steps</legend>
                {draft.steps.map((s, i) => (
                  <div key={i} className="form-grid" style={{ marginBottom: 10 }}>
                    <Field label={`Step ${i + 1} action`}>{(p) => <input {...p} value={s.action} onChange={(e) => setStep(i, "action", e.target.value)} />}</Field>
                    <Field label={`Step ${i + 1} expected`}>{(p) => <input {...p} value={s.expected} onChange={(e) => setStep(i, "expected", e.target.value)} />}</Field>
                    <div className="full">
                      <button type="button" className="btn ghost small" disabled={draft.steps.length === 1} onClick={() => setDraft({ ...draft, steps: draft.steps.filter((_, j) => j !== i) })}>
                        Remove step {i + 1}
                      </button>
                    </div>
                  </div>
                ))}
                {errors.steps && <div className="field-error">{errors.steps}</div>}
                <button type="button" className="btn ghost small" onClick={() => setDraft({ ...draft, steps: [...draft.steps, { action: "", expected: "" }] })}>Add step</button>
              </fieldset>
              <fieldset className="full" style={{ border: "1px solid var(--line)", borderRadius: 8 }}>
                <legend>Covers requirements</legend>
                {reqs.data?.length === 0 && <div className="muted">No requirements in this project yet.</div>}
                {reqs.data?.map((r) => (
                  <label key={r.id} style={{ display: "flex", gap: 8, alignItems: "center", padding: "4px 0" }}>
                    <input
                      type="checkbox"
                      style={{ width: "auto" }}
                      checked={draft.requirement_ids.includes(r.id)}
                      onChange={(e) => setDraft({ ...draft, requirement_ids: e.target.checked ? [...draft.requirement_ids, r.id] : draft.requirement_ids.filter((x) => x !== r.id) })}
                    />
                    REQ-{r.id} {r.title}
                  </label>
                ))}
              </fieldset>
            </div>
            <div className="form-actions">
              <button type="button" className="btn ghost" onClick={() => setDraft(null)}>Cancel</button>
              <button className="btn" disabled={busy}>Save test case</button>
            </div>
          </form>
        </Modal>
      )}
      {history && (
        <Modal title={`History: ${history.title}`} onClose={() => setHistory(null)}>
          {history.rows.length === 0 ? (
            <div className="muted">This test case has never been executed.</div>
          ) : (
            <table>
              <thead><tr><th>When</th><th>Result</th><th>Run</th><th>Actual result</th></tr></thead>
              <tbody>
                {history.rows.map((h) => (
                  <tr key={h.id}><td>{fmtDateTime(h.executed_at)}</td><td><Pill value={h.status} /></td><td>#{h.run_id}</td><td>{h.actual_result || "—"}</td></tr>
                ))}
              </tbody>
            </table>
          )}
        </Modal>
      )}
    </>
  );
}
