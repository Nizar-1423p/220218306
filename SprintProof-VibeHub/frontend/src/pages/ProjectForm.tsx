import type { ProjectStatus } from "../types";
import { Field, label } from "../ui";

export interface ProjectDraft {
  name: string;
  description: string;
  status: ProjectStatus;
  start_date: string;
  end_date: string;
}

export function validateProject(d: ProjectDraft): Record<string, string> {
  const e: Record<string, string> = {};
  if (!d.name.trim()) e.name = "Project name is required";
  else if (d.name.length > 160) e.name = "Keep the name under 160 characters";
  if (d.start_date && d.end_date && d.end_date < d.start_date) e.end_date = "End date cannot be before the start date";
  return e;
}

const STATUSES: ProjectStatus[] = ["planned", "active", "on_hold", "completed", "archived"];

export function ProjectForm({
  draft,
  setDraft,
  errors,
}: {
  draft: ProjectDraft;
  setDraft: (d: ProjectDraft) => void;
  errors: Record<string, string>;
}) {
  const set = <K extends keyof ProjectDraft>(k: K, v: ProjectDraft[K]) => setDraft({ ...draft, [k]: v });
  return (
    <div className="form-grid">
      <div className="full">
        <Field label="Name" error={errors.name}>
          {(p) => <input {...p} value={draft.name} onChange={(e) => set("name", e.target.value)} />}
        </Field>
      </div>
      <div className="full">
        <Field label="Description">
          {(p) => <textarea {...p} rows={3} value={draft.description} onChange={(e) => set("description", e.target.value)} />}
        </Field>
      </div>
      <Field label="Status">
        {(p) => (
          <select {...p} value={draft.status} onChange={(e) => set("status", e.target.value as ProjectStatus)}>
            {STATUSES.map((s) => <option key={s} value={s}>{label(s)}</option>)}
          </select>
        )}
      </Field>
      <div />
      <Field label="Start date">
        {(p) => <input {...p} type="date" value={draft.start_date} onChange={(e) => set("start_date", e.target.value)} />}
      </Field>
      <Field label="End date" error={errors.end_date}>
        {(p) => <input {...p} type="date" value={draft.end_date} onChange={(e) => set("end_date", e.target.value)} />}
      </Field>
    </div>
  );
}
