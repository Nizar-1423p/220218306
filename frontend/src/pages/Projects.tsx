import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { get, post } from "../api";
import { useAuth } from "../auth";
import { can } from "../permissions";
import type { Project, ProjectStatus } from "../types";
import { Async, EmptyState, fmtDate, Modal, Pill, Progress, useAction, useLoad } from "../ui";
import { ProjectForm, validateProject, type ProjectDraft } from "./ProjectForm";

export default function Projects() {
  const { user } = useAuth();
  const state = useLoad(() => get<Project[]>("/projects"), []);
  const [creating, setCreating] = useState(false);
  const { run, busy } = useAction();
  const [draft, setDraft] = useState<ProjectDraft>({ name: "", description: "", status: "planned" as ProjectStatus, start_date: "", end_date: "" });
  const [errors, setErrors] = useState<Record<string, string>>({});

  async function create(e: FormEvent) {
    e.preventDefault();
    const errs = validateProject(draft);
    setErrors(errs);
    if (Object.keys(errs).length) return;
    const ok = await run(
      () => post("/projects", { ...draft, start_date: draft.start_date || null, end_date: draft.end_date || null }),
      "Project created",
    );
    if (ok) {
      setCreating(false);
      setDraft({ name: "", description: "", status: "planned", start_date: "", end_date: "" });
      state.reload();
    }
  }

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Projects</h1>
          <div className="sub">Every project you can see</div>
        </div>
        {can(user?.role, "project.write") && <button className="btn" onClick={() => setCreating(true)}>New project</button>}
      </div>
      <Async state={state}>
        {(projects) =>
          projects.length === 0 ? (
            <EmptyState>No projects yet.{can(user?.role, "project.write") ? " Create the first one." : " Ask your project manager to add you to one."}</EmptyState>
          ) : (
            <div className="table-wrap">
              <table>
                <thead><tr><th>Name</th><th>Status</th><th>Dates</th><th style={{ width: 200 }}>Progress</th></tr></thead>
                <tbody>
                  {projects.map((p) => (
                    <tr key={p.id}>
                      <td><Link to={`/projects/${p.id}`}><b>{p.name}</b></Link><div className="muted">{p.description.slice(0, 90)}</div></td>
                      <td><Pill value={p.status} /></td>
                      <td className="muted">{fmtDate(p.start_date)} → {fmtDate(p.end_date)}</td>
                      <td><Progress value={p.progress} name={`${p.name} progress`} /><span className="muted mono">{Math.round(p.progress)}%</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )
        }
      </Async>
      {creating && (
        <Modal title="New project" onClose={() => setCreating(false)}>
          <form onSubmit={create} noValidate>
            <ProjectForm draft={draft} setDraft={setDraft} errors={errors} />
            <div className="form-actions">
              <button type="button" className="btn ghost" onClick={() => setCreating(false)}>Cancel</button>
              <button className="btn" disabled={busy}>Create project</button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
