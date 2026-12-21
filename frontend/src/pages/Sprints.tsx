import { useState, type FormEvent } from "react";
import { del, get, patch, post, put } from "../api";
import { useAuth } from "../auth";
import { can } from "../permissions";
import type { Requirement, Sprint, SprintBoard, SprintStatus, Task, TaskStatus } from "../types";
import { Async, EmptyState, Field, fmtDate, label, Modal, Pill, Ring, useAction, useLoad } from "../ui";
import { useProject } from "./ProjectLayout";

const COLUMNS: TaskStatus[] = ["todo", "in_progress", "done"];
const SPRINT_STATUSES: SprintStatus[] = ["planned", "active", "closed"];

export default function Sprints() {
  const { user } = useAuth();
  const { projectId, members } = useProject();
  const isPm = can(user?.role, "sprint.write");
  const { run, busy } = useAction();
  const sprints = useLoad(() => get<Sprint[]>(`/projects/${projectId}/sprints`), [projectId]);
  const tasks = useLoad(() => get<Task[]>(`/projects/${projectId}/tasks`), [projectId]);
  const reqs = useLoad(() => get<Requirement[]>(`/projects/${projectId}/requirements`), [projectId]);
  const [selected, setSelected] = useState<number | "backlog" | null>(null);
  const board = useLoad(
    () => (typeof selected === "number" ? get<SprintBoard>(`/projects/${projectId}/sprints/${selected}/board`) : Promise.resolve(null)),
    [projectId, selected],
  );
  const [addReq, setAddReq] = useState("");

  const [sprintForm, setSprintForm] = useState<{ id: number | null; name: string; goal: string; start_date: string; end_date: string; status: SprintStatus } | null>(null);
  const [sprintErr, setSprintErr] = useState<Record<string, string>>({});
  const [taskForm, setTaskForm] = useState<{ title: string; sprint_id: string; requirement_id: string; assignee_id: string } | null>(null);
  const [taskErr, setTaskErr] = useState("");

  const reloadAll = () => {
    sprints.reload();
    tasks.reload();
    board.reload();
  };

  async function saveSprint(e: FormEvent) {
    e.preventDefault();
    if (!sprintForm) return;
    const errs: Record<string, string> = {};
    if (!sprintForm.name.trim()) errs.name = "Sprint name is required";
    if (sprintForm.start_date && sprintForm.end_date && sprintForm.end_date < sprintForm.start_date) errs.end_date = "End date cannot be before the start date";
    setSprintErr(errs);
    if (Object.keys(errs).length) return;
    const { id, ...rest } = sprintForm;
    const body = { ...rest, start_date: rest.start_date || null, end_date: rest.end_date || null };
    const base = `/projects/${projectId}/sprints`;
    if (await run(() => (id ? put(`${base}/${id}`, body) : post(base, body)), id ? "Sprint updated" : "Sprint created")) {
      setSprintForm(null);
      reloadAll();
    }
  }

  async function saveTask(e: FormEvent) {
    e.preventDefault();
    if (!taskForm) return;
    if (!taskForm.title.trim()) return setTaskErr("Task title is required");
    setTaskErr("");
    const body = {
      title: taskForm.title,
      sprint_id: taskForm.sprint_id ? Number(taskForm.sprint_id) : null,
      requirement_id: taskForm.requirement_id ? Number(taskForm.requirement_id) : null,
      assignee_id: taskForm.assignee_id ? Number(taskForm.assignee_id) : null,
    };
    if (await run(() => post(`/projects/${projectId}/tasks`, body), "Task created")) {
      setTaskForm(null);
      reloadAll();
    }
  }

  const moveTask = async (t: Task, status: TaskStatus) => {
    if (await run(() => patch(`/projects/${projectId}/tasks/${t.id}`, { status }))) reloadAll();
  };
  const canMove = (t: Task) => isPm || t.assignee_id === user?.id;
  const person = (id: number | null) => members.find((m) => m.id === id)?.name;

  return (
    <>
      <div className="row between">
        <h2>Sprints</h2>
        {isPm && (
          <div className="row">
            <button className="btn ghost" onClick={() => setTaskForm({ title: "", sprint_id: typeof selected === "number" ? String(selected) : "", requirement_id: "", assignee_id: "" })}>New task</button>
            <button className="btn" onClick={() => { setSprintErr({}); setSprintForm({ id: null, name: "", goal: "", start_date: "", end_date: "", status: "planned" }); }}>New sprint</button>
          </div>
        )}
      </div>
      <Async state={sprints}>
        {(list) =>
          list.length === 0 ? (
            <EmptyState>No sprints yet.{isPm ? " Create the first sprint to start planning." : ""}</EmptyState>
          ) : (
            <div className="table-wrap">
              <table>
                <thead><tr><th>Sprint</th><th>Status</th><th>Dates</th><th style={{ width: 180 }}>Progress</th><th /></tr></thead>
                <tbody>
                  {list.map((s) => (
                    <tr key={s.id}>
                      <td><b>{s.name}</b><div className="muted">{s.goal}</div></td>
                      <td><Pill value={s.status} /></td>
                      <td className="muted">{fmtDate(s.start_date)} → {fmtDate(s.end_date)}</td>
                      <td><div className="row"><Ring value={s.requirement_total ? (100 * s.requirement_verified) / s.requirement_total : 0} label={`${s.requirement_verified}/${s.requirement_total}`} name={`${s.name}: ${s.requirement_verified} of ${s.requirement_total} requirements verified`} /><span className="muted mono">{s.requirement_verified}/{s.requirement_total} requirements verified · {s.task_done}/{s.task_total} tasks</span></div></td>
                      <td className="actions">
                        <button className="btn ghost small" onClick={() => setSelected(s.id)}>Board</button>{" "}
                        {isPm && (
                          <>
                            <button className="btn ghost small" aria-label={`Edit ${s.name}`} onClick={() => { setSprintErr({}); setSprintForm({ id: s.id, name: s.name, goal: s.goal, start_date: s.start_date ?? "", end_date: s.end_date ?? "", status: s.status }); }}>Edit</button>{" "}
                            <button
                              className="btn ghost small"
                              aria-label={`Delete ${s.name}`}
                              onClick={async () => {
                                if (!window.confirm(`Delete ${s.name}? Its tasks move to the backlog.`)) return;
                                if (await run(() => del(`/projects/${projectId}/sprints/${s.id}`), "Sprint deleted")) {
                                  if (selected === s.id) setSelected(null);
                                  reloadAll();
                                }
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

      <div className="row between">
        <h2>Sprint board{typeof selected === "number" ? `: ${sprints.data?.find((s) => s.id === selected)?.name ?? ""}` : selected === "backlog" ? ": Backlog" : ""}</h2>
        <div className="row">
          <button className={`btn small ${selected === "backlog" ? "dark" : "ghost"}`} onClick={() => setSelected("backlog")}>Backlog</button>
          {sprints.data?.map((s) => (
            <button key={s.id} className={`btn small ${selected === s.id ? "dark" : "ghost"}`} onClick={() => setSelected(s.id)}>{s.name}</button>
          ))}
        </div>
      </div>
      {typeof selected === "number" && (
        <Async state={board}>
          {(b) =>
            b && (
              <section className="card" aria-label="Requirements in this sprint">
                <div className="row between">
                  <h3>Requirements in this sprint</h3>
                  <span className="muted mono">
                    {b.counts.verified} verified · {b.counts.failed} failed · {b.counts.waiting_for_tests} waiting for tests
                  </span>
                </div>
                {b.requirements.length === 0 ? (
                  <div className="muted">No requirements planned in this sprint yet.</div>
                ) : (
                  <div className="table-wrap">
                    <table>
                      <thead><tr><th>ID</th><th>Requirement</th><th>Priority</th><th>Tests</th><th>Live status</th>{isPm && <th />}</tr></thead>
                      <tbody>
                        {b.requirements.map((r) => (
                          <tr key={r.id}>
                            <td className="mono">REQ-{r.id}</td>
                            <td>{r.title}</td>
                            <td><Pill value={r.priority} /></td>
                            <td className="mono">{r.test_ids.length}</td>
                            <td><Pill value={r.status} /></td>
                            {isPm && (
                              <td className="actions">
                                <button
                                  className="btn ghost small"
                                  aria-label={`Remove REQ-${r.id} from sprint`}
                                  onClick={async () => (await run(() => del(`/projects/${projectId}/sprints/${selected}/requirements/${r.id}`), "Requirement removed from sprint")) && reloadAll()}
                                >
                                  Remove
                                </button>
                              </td>
                            )}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
                {isPm && (
                  <div className="row">
                    <select aria-label="Requirement to add to this sprint" value={addReq} onChange={(e) => setAddReq(e.target.value)} style={{ width: "auto" }}>
                      <option value="">Choose a requirement…</option>
                      {reqs.data?.filter((r) => !b.requirements.some((x) => x.id === r.id)).map((r) => <option key={r.id} value={r.id}>REQ-{r.id} {r.title.slice(0, 60)}</option>)}
                    </select>
                    <button
                      className="btn small"
                      disabled={!addReq || busy}
                      onClick={async () => {
                        if (await run(() => post(`/projects/${projectId}/sprints/${selected}/requirements`, { requirement_id: Number(addReq) }), "Requirement added to sprint")) {
                          setAddReq("");
                          reloadAll();
                        }
                      }}
                    >
                      Add to sprint
                    </button>
                  </div>
                )}
              </section>
            )
          }
        </Async>
      )}
      <Async state={tasks}>
        {(all) => {
          if (selected === null) return <EmptyState>Choose a sprint or the backlog to see its tasks.</EmptyState>;
          const visible = all.filter((t) => (selected === "backlog" ? t.sprint_id === null : t.sprint_id === selected));
          return (
            <div className="board">
              {COLUMNS.map((col) => (
                <div key={col} className="column" aria-label={label(col)}>
                  <h3>{label(col)} <span className="muted">({visible.filter((t) => t.status === col).length})</span></h3>
                  {visible.filter((t) => t.status === col).map((t) => (
                    <div key={t.id} className="task">
                      <div>{t.title}</div>
                      <div className="muted">
                        {t.requirement_id ? `REQ-${t.requirement_id}` : "No requirement"}
                        {person(t.assignee_id) ? ` · ${person(t.assignee_id)}` : ""}
                      </div>
                      <div className="row">
                        {canMove(t) && (
                          <select aria-label={`Move task ${t.title}`} value={t.status} disabled={busy} onChange={(e) => moveTask(t, e.target.value as TaskStatus)} style={{ width: "auto" }}>
                            {COLUMNS.map((c) => <option key={c} value={c}>{label(c)}</option>)}
                          </select>
                        )}
                        {isPm && (
                          <button
                            className="btn ghost small"
                            aria-label={`Delete task ${t.title}`}
                            onClick={async () => (await run(() => del(`/projects/${projectId}/tasks/${t.id}`), "Task deleted")) && reloadAll()}
                          >
                            Delete
                          </button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              ))}
            </div>
          );
        }}
      </Async>

      {sprintForm && (
        <Modal title={sprintForm.id ? "Edit sprint" : "New sprint"} onClose={() => setSprintForm(null)}>
          <form onSubmit={saveSprint} noValidate>
            <div className="form-grid">
              <div className="full"><Field label="Name" error={sprintErr.name}>{(p) => <input {...p} value={sprintForm.name} onChange={(e) => setSprintForm({ ...sprintForm, name: e.target.value })} />}</Field></div>
              <div className="full"><Field label="Goal">{(p) => <textarea {...p} rows={2} value={sprintForm.goal} onChange={(e) => setSprintForm({ ...sprintForm, goal: e.target.value })} />}</Field></div>
              <Field label="Start date">{(p) => <input {...p} type="date" value={sprintForm.start_date} onChange={(e) => setSprintForm({ ...sprintForm, start_date: e.target.value })} />}</Field>
              <Field label="End date" error={sprintErr.end_date}>{(p) => <input {...p} type="date" value={sprintForm.end_date} onChange={(e) => setSprintForm({ ...sprintForm, end_date: e.target.value })} />}</Field>
              <Field label="Status">
                {(p) => (
                  <select {...p} value={sprintForm.status} onChange={(e) => setSprintForm({ ...sprintForm, status: e.target.value as SprintStatus })}>
                    {SPRINT_STATUSES.map((s) => <option key={s} value={s}>{label(s)}</option>)}
                  </select>
                )}
              </Field>
            </div>
            <div className="form-actions">
              <button type="button" className="btn ghost" onClick={() => setSprintForm(null)}>Cancel</button>
              <button className="btn" disabled={busy}>Save sprint</button>
            </div>
          </form>
        </Modal>
      )}
      {taskForm && (
        <Modal title="New task" onClose={() => setTaskForm(null)}>
          <form onSubmit={saveTask} noValidate className="stack">
            <Field label="Title" error={taskErr}>{(p) => <input {...p} value={taskForm.title} onChange={(e) => setTaskForm({ ...taskForm, title: e.target.value })} />}</Field>
            <Field label="Sprint">
              {(p) => (
                <select {...p} value={taskForm.sprint_id} onChange={(e) => setTaskForm({ ...taskForm, sprint_id: e.target.value })}>
                  <option value="">Backlog (no sprint)</option>
                  {sprints.data?.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
                </select>
              )}
            </Field>
            <Field label="Requirement">
              {(p) => (
                <select {...p} value={taskForm.requirement_id} onChange={(e) => setTaskForm({ ...taskForm, requirement_id: e.target.value })}>
                  <option value="">None</option>
                  {reqs.data?.map((r) => <option key={r.id} value={r.id}>REQ-{r.id} {r.title.slice(0, 50)}</option>)}
                </select>
              )}
            </Field>
            <Field label="Assignee">
              {(p) => (
                <select {...p} value={taskForm.assignee_id} onChange={(e) => setTaskForm({ ...taskForm, assignee_id: e.target.value })}>
                  <option value="">Unassigned</option>
                  {members.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
                </select>
              )}
            </Field>
            <div className="form-actions">
              <button type="button" className="btn ghost" onClick={() => setTaskForm(null)}>Cancel</button>
              <button className="btn" disabled={busy}>Create task</button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
