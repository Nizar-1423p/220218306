import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { del, get, post, put } from "../api";
import { useAuth } from "../auth";
import { can, ROLE_LABEL } from "../permissions";
import type { User } from "../types";
import { fmtDate, Field, Modal, Progress, useAction, useLoad } from "../ui";
import { ProjectForm, validateProject, type ProjectDraft } from "./ProjectForm";
import { useProject } from "./ProjectLayout";

export default function Overview() {
  const { user } = useAuth();
  const { project, projectId, members, reload } = useProject();
  const navigate = useNavigate();
  const { run, busy } = useAction();
  const isPm = can(user?.role, "project.write");
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState<ProjectDraft>({
    name: project.name,
    description: project.description,
    status: project.status,
    start_date: project.start_date ?? "",
    end_date: project.end_date ?? "",
  });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const directory = useLoad(() => (isPm ? get<User[]>("/users/directory") : Promise.resolve([] as User[])), [isPm]);
  const [newMember, setNewMember] = useState("");

  async function save(e: FormEvent) {
    e.preventDefault();
    const errs = validateProject(draft);
    setErrors(errs);
    if (Object.keys(errs).length) return;
    const ok = await run(
      () => put(`/projects/${projectId}`, { ...draft, start_date: draft.start_date || null, end_date: draft.end_date || null }),
      "Project updated",
    );
    if (ok) {
      setEditing(false);
      reload();
    }
  }

  const candidates = (directory.data ?? []).filter((u) => !members.some((m) => m.id === u.id));

  return (
    <>
      <div className="grid cols-32">
        <section className="card stack">
          <div className="row between">
            <h2>Details</h2>
            {isPm && (
              <div className="row">
                <button className="btn ghost small" onClick={() => setEditing(true)}>Edit</button>
                {project.status !== "archived" && (
                  <button
                    className="btn ghost small"
                    disabled={busy}
                    onClick={async () => {
                      if (!window.confirm("Archive this project? Its data is kept.")) return;
                      if (await run(() => del(`/projects/${projectId}`), "Project archived")) navigate("/projects");
                    }}
                  >
                    Archive
                  </button>
                )}
              </div>
            )}
          </div>
          <p style={{ margin: 0 }}>{project.description || <span className="muted">No description.</span>}</p>
          <div className="muted">Dates: {fmtDate(project.start_date)} → {fmtDate(project.end_date)}</div>
          <div>
            <div className="row between"><span>Progress (tasks done)</span><b className="mono">{Math.round(project.progress)}%</b></div>
            <Progress value={project.progress} name="Project progress" />
          </div>
        </section>
        <section className="card stack">
          <h2>Members</h2>
          {members.map((m) => (
            <div key={m.id} className="row between">
              <span><b>{m.name}</b> <span className="muted">· {ROLE_LABEL[m.role]}</span></span>
              {isPm && m.id !== user?.id && (
                <button
                  className="btn ghost small"
                  onClick={async () => (await run(() => del(`/projects/${projectId}/members/${m.id}`), "Member removed")) && reload()}
                >
                  Remove
                </button>
              )}
            </div>
          ))}
          {isPm && candidates.length > 0 && (
            <form
              className="row"
              onSubmit={async (e) => {
                e.preventDefault();
                if (!newMember) return;
                if (await run(() => post(`/projects/${projectId}/members`, { user_id: Number(newMember) }), "Member added")) {
                  setNewMember("");
                  reload();
                }
              }}
            >
              <Field label="Add member">
                {(p) => (
                  <select {...p} value={newMember} onChange={(e) => setNewMember(e.target.value)}>
                    <option value="">Choose a user…</option>
                    {candidates.map((u) => <option key={u.id} value={u.id}>{u.name} ({u.role.toUpperCase()})</option>)}
                  </select>
                )}
              </Field>
              <button className="btn small" style={{ alignSelf: "flex-end" }} disabled={!newMember}>Add</button>
            </form>
          )}
        </section>
      </div>
      {editing && (
        <Modal title="Edit project" onClose={() => setEditing(false)}>
          <form onSubmit={save} noValidate>
            <ProjectForm draft={draft} setDraft={setDraft} errors={errors} />
            <div className="form-actions">
              <button type="button" className="btn ghost" onClick={() => setEditing(false)}>Cancel</button>
              <button className="btn" disabled={busy}>Save changes</button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
