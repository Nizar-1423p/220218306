import { useState, type FormEvent } from "react";
import { del, get, post, put } from "../api";
import { useAuth } from "../auth";
import { can } from "../permissions";
import type { Epic, Priority, Requirement } from "../types";
import { Async, EmptyState, Field, label, Modal, Pill, useAction, useLoad } from "../ui";
import { useProject } from "./ProjectLayout";

const PRIORITIES: Priority[] = ["low", "medium", "high", "critical"];

interface ReqDraft {
  title: string;
  description: string;
  acceptance_criteria: string;
  priority: Priority;
  epic_id: string;
}
const emptyReq: ReqDraft = { title: "", description: "", acceptance_criteria: "", priority: "medium", epic_id: "" };

export default function Requirements() {
  const { user } = useAuth();
  const { projectId } = useProject();
  const canWrite = can(user?.role, "requirement.write");
  const canEpic = can(user?.role, "epic.write");
  const { run, busy } = useAction();

  const [filters, setFilters] = useState({ q: "", epic_id: "", priority: "", has_tests: "", status: "" });
  const [applied, setApplied] = useState(filters);
  const qs = new URLSearchParams(Object.entries(applied).filter(([, v]) => v)).toString();

  const epics = useLoad(() => get<Epic[]>(`/projects/${projectId}/epics`), [projectId]);
  const reqs = useLoad(() => get<Requirement[]>(`/projects/${projectId}/requirements?${qs}`), [projectId, qs]);

  const [editingReq, setEditingReq] = useState<{ id: number | null; draft: ReqDraft } | null>(null);
  const [reqErr, setReqErr] = useState<Record<string, string>>({});
  const [epicDialog, setEpicDialog] = useState<{ id: number | null; title: string; description: string; priority: Priority } | null>(null);
  const [epicErr, setEpicErr] = useState("");

  const epicName = (id: number | null) => epics.data?.find((e) => e.id === id)?.title ?? "—";

  async function saveReq(e: FormEvent) {
    e.preventDefault();
    if (!editingReq) return;
    const d = editingReq.draft;
    const errs: Record<string, string> = {};
    if (!d.title.trim()) errs.title = "Title is required";
    setReqErr(errs);
    if (Object.keys(errs).length) return;
    const body = { ...d, epic_id: d.epic_id ? Number(d.epic_id) : null };
    const base = `/projects/${projectId}/requirements`;
    const ok = await run(
      () => (editingReq.id ? put(`${base}/${editingReq.id}`, body) : post(base, body)),
      editingReq.id ? "Requirement updated" : "Requirement created",
    );
    if (ok) {
      setEditingReq(null);
      reqs.reload();
    }
  }

  async function saveEpic(e: FormEvent) {
    e.preventDefault();
    if (!epicDialog) return;
    if (!epicDialog.title.trim()) return setEpicErr("Epic title is required");
    setEpicErr("");
    const base = `/projects/${projectId}/epics`;
    const body = { title: epicDialog.title, description: epicDialog.description, priority: epicDialog.priority };
    const ok = await run(
      () => (epicDialog.id ? put(`${base}/${epicDialog.id}`, body) : post(base, body)),
      epicDialog.id ? "Epic updated" : "Epic created",
    );
    if (ok) {
      setEpicDialog(null);
      epics.reload();
      reqs.reload();
    }
  }

  return (
    <>
      <section className="card">
        <div className="row between" style={{ marginBottom: 12 }}>
          <h2>Epics</h2>
          {canEpic && <button className="btn small" onClick={() => setEpicDialog({ id: null, title: "", description: "", priority: "medium" })}>New epic</button>}
        </div>
        <Async state={epics}>
          {(list) =>
            list.length === 0 ? (
              <div className="muted">No epics yet.</div>
            ) : (
              <div className="row">
                {list.map((ep) => (
                  <span key={ep.id} className="pill neutral" style={{ padding: "6px 12px" }}>
                    {ep.title} <span className="muted">({label(ep.priority)})</span>
                    {canEpic && (
                      <>
                        {" "}
                        <button className="btn ghost small" onClick={() => setEpicDialog(ep)} aria-label={`Edit epic ${ep.title}`}>Edit</button>
                        <button
                          className="btn ghost small"
                          aria-label={`Delete epic ${ep.title}`}
                          onClick={async () => {
                            if (!window.confirm(`Delete epic "${ep.title}"? Its requirements are kept without an epic.`)) return;
                            if (await run(() => del(`/projects/${projectId}/epics/${ep.id}`), "Epic deleted")) {
                              epics.reload();
                              reqs.reload();
                            }
                          }}
                        >
                          Delete
                        </button>
                      </>
                    )}
                  </span>
                ))}
              </div>
            )
          }
        </Async>
      </section>

      <form
        className="filters"
        aria-label="Filter requirements"
        onSubmit={(e) => {
          e.preventDefault();
          setApplied(filters);
        }}
      >
        <div style={{ flex: "1 1 220px" }}>
          <Field label="Search">{(p) => <input {...p} type="search" placeholder="Title, description or criteria" value={filters.q} onChange={(e) => setFilters({ ...filters, q: e.target.value })} />}</Field>
        </div>
        <Field label="Epic">
          {(p) => (
            <select {...p} value={filters.epic_id} onChange={(e) => setFilters({ ...filters, epic_id: e.target.value })}>
              <option value="">All epics</option>
              {epics.data?.map((ep) => <option key={ep.id} value={ep.id}>{ep.title}</option>)}
            </select>
          )}
        </Field>
        <Field label="Priority">
          {(p) => (
            <select {...p} value={filters.priority} onChange={(e) => setFilters({ ...filters, priority: e.target.value })}>
              <option value="">Any</option>
              {PRIORITIES.map((x) => <option key={x} value={x}>{label(x)}</option>)}
            </select>
          )}
        </Field>
        <Field label="Linked tests">
          {(p) => (
            <select {...p} value={filters.has_tests} onChange={(e) => setFilters({ ...filters, has_tests: e.target.value })}>
              <option value="">Any</option>
              <option value="true">Has tests</option>
              <option value="false">No tests</option>
            </select>
          )}
        </Field>
        <Field label="Status">
          {(p) => (
            <select {...p} value={filters.status} onChange={(e) => setFilters({ ...filters, status: e.target.value })}>
              <option value="">Any</option>
              <option value="waiting_for_tests">Waiting for tests</option>
              <option value="failed">Failed</option>
              <option value="verified">Verified</option>
            </select>
          )}
        </Field>
        <button className="btn dark">Filter</button>
        <button
          type="button"
          className="btn ghost"
          onClick={() => {
            const empty = { q: "", epic_id: "", priority: "", has_tests: "", status: "" };
            setFilters(empty);
            setApplied(empty);
          }}
        >
          Clear
        </button>
      </form>

      <div className="row between">
        <h2>Requirements</h2>
        {canWrite && <button className="btn" onClick={() => { setReqErr({}); setEditingReq({ id: null, draft: emptyReq }); }}>New requirement</button>}
      </div>
      <Async state={reqs}>
        {(list) =>
          list.length === 0 ? (
            <EmptyState>{qs ? "No requirements match these filters." : "No requirements yet."}</EmptyState>
          ) : (
            <div className="table-wrap">
              <table>
                <thead><tr><th>ID</th><th>Requirement</th><th>Epic</th><th>Priority</th><th>Tests</th><th>Status</th>{canWrite && <th />}</tr></thead>
                <tbody>
                  {list.map((r) => (
                    <tr key={r.id}>
                      <td><b>REQ-{r.id}</b></td>
                      <td>{r.title}{r.acceptance_criteria && <div className="muted">{r.acceptance_criteria.slice(0, 100)}</div>}</td>
                      <td>{epicName(r.epic_id)}</td>
                      <td><Pill value={r.priority} /></td>
                      <td className="mono">{r.test_ids.length}</td>
                      <td><Pill value={r.status} /></td>
                      {canWrite && (
                        <td className="actions">
                          <button
                            className="btn ghost small"
                            aria-label={`Edit REQ-${r.id}`}
                            onClick={() => {
                              setReqErr({});
                              setEditingReq({ id: r.id, draft: { title: r.title, description: r.description, acceptance_criteria: r.acceptance_criteria, priority: r.priority, epic_id: r.epic_id ? String(r.epic_id) : "" } });
                            }}
                          >
                            Edit
                          </button>{" "}
                          <button
                            className="btn ghost small"
                            aria-label={`Delete REQ-${r.id}`}
                            onClick={async () => {
                              if (!window.confirm(`Delete REQ-${r.id}?`)) return;
                              if (await run(() => del(`/projects/${projectId}/requirements/${r.id}`), "Requirement deleted")) reqs.reload();
                            }}
                          >
                            Delete
                          </button>
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )
        }
      </Async>

      {editingReq && (
        <Modal title={editingReq.id ? `Edit REQ-${editingReq.id}` : "New requirement"} onClose={() => setEditingReq(null)}>
          <form onSubmit={saveReq} noValidate>
            <div className="form-grid">
              <div className="full">
                <Field label="Title" error={reqErr.title}>
                  {(p) => <input {...p} value={editingReq.draft.title} onChange={(e) => setEditingReq({ ...editingReq, draft: { ...editingReq.draft, title: e.target.value } })} />}
                </Field>
              </div>
              <div className="full">
                <Field label="Description">
                  {(p) => <textarea {...p} rows={3} value={editingReq.draft.description} onChange={(e) => setEditingReq({ ...editingReq, draft: { ...editingReq.draft, description: e.target.value } })} />}
                </Field>
              </div>
              <div className="full">
                <Field label="Acceptance criteria">
                  {(p) => <textarea {...p} rows={3} value={editingReq.draft.acceptance_criteria} onChange={(e) => setEditingReq({ ...editingReq, draft: { ...editingReq.draft, acceptance_criteria: e.target.value } })} />}
                </Field>
              </div>
              <Field label="Priority">
                {(p) => (
                  <select {...p} value={editingReq.draft.priority} onChange={(e) => setEditingReq({ ...editingReq, draft: { ...editingReq.draft, priority: e.target.value as Priority } })}>
                    {PRIORITIES.map((x) => <option key={x} value={x}>{label(x)}</option>)}
                  </select>
                )}
              </Field>
              <Field label="Epic">
                {(p) => (
                  <select {...p} value={editingReq.draft.epic_id} onChange={(e) => setEditingReq({ ...editingReq, draft: { ...editingReq.draft, epic_id: e.target.value } })}>
                    <option value="">No epic</option>
                    {epics.data?.map((ep) => <option key={ep.id} value={ep.id}>{ep.title}</option>)}
                  </select>
                )}
              </Field>
            </div>
            <div className="form-actions">
              <button type="button" className="btn ghost" onClick={() => setEditingReq(null)}>Cancel</button>
              <button className="btn" disabled={busy}>Save requirement</button>
            </div>
          </form>
        </Modal>
      )}
      {epicDialog && (
        <Modal title={epicDialog.id ? "Edit epic" : "New epic"} onClose={() => setEpicDialog(null)}>
          <form onSubmit={saveEpic} noValidate className="stack">
            <Field label="Title" error={epicErr}>
              {(p) => <input {...p} value={epicDialog.title} onChange={(e) => setEpicDialog({ ...epicDialog, title: e.target.value })} />}
            </Field>
            <Field label="Description">
              {(p) => <textarea {...p} rows={3} value={epicDialog.description} onChange={(e) => setEpicDialog({ ...epicDialog, description: e.target.value })} />}
            </Field>
          <Field label="Priority">
            {(p) => (
              <select {...p} value={epicDialog.priority} onChange={(e) => setEpicDialog({ ...epicDialog, priority: e.target.value as Priority })}>
                {PRIORITIES.map((x) => <option key={x} value={x}>{label(x)}</option>)}
              </select>
            )}
          </Field>
            <div className="form-actions">
              <button type="button" className="btn ghost" onClick={() => setEpicDialog(null)}>Cancel</button>
              <button className="btn" disabled={busy}>Save epic</button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
