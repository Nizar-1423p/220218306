import { useState, type FormEvent } from "react";
import { get, patch, post } from "../api";
import { useAuth } from "../auth";
import { ROLE_LABEL } from "../permissions";
import type { Role, User } from "../types";
import { Async, Field, Modal, Pill, useAction, useLoad } from "../ui";

const ROLES: Role[] = ["pm", "ba", "qa"];

export default function Users() {
  const { user: me } = useAuth();
  const users = useLoad(() => get<User[]>("/users"), []);
  const { run, busy } = useAction();
  const [form, setForm] = useState<{ name: string; email: string; password: string; role: Role } | null>(null);
  const [errors, setErrors] = useState<Record<string, string>>({});

  async function create(e: FormEvent) {
    e.preventDefault();
    if (!form) return;
    const errs: Record<string, string> = {};
    if (!form.name.trim()) errs.name = "Name is required";
    if (!/^\S+@\S+\.\S+$/.test(form.email)) errs.email = "Enter a valid email address";
    if (form.password.length < 8) errs.password = "Use at least 8 characters"; // pragma: allowlist secret
    setErrors(errs);
    if (Object.keys(errs).length) return;
    if (await run(() => post("/users", form), "User created")) {
      setForm(null);
      users.reload();
    }
  }

  const update = async (u: User, body: Partial<User>, ok: string) => (await run(() => patch(`/users/${u.id}`, body), ok)) && users.reload();

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Users and roles</h1>
          <div className="sub">Accounts are created here; there is no self-registration.</div>
        </div>
        <button className="btn" onClick={() => { setErrors({}); setForm({ name: "", email: "", password: "", role: "qa" }); }}>New user</button>
      </div>
      <Async state={users}>
        {(list) => (
          <div className="table-wrap">
            <table>
              <thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Status</th><th /></tr></thead>
              <tbody>
                {list.map((u) => (
                  <tr key={u.id}>
                    <td><b>{u.name}</b></td>
                    <td>{u.email}</td>
                    <td>
                      <select aria-label={`Role of ${u.name}`} value={u.role} disabled={u.id === me?.id || busy} onChange={(e) => update(u, { role: e.target.value as Role }, "Role updated")} style={{ width: "auto" }}>
                        {ROLES.map((r) => <option key={r} value={r}>{ROLE_LABEL[r]}</option>)}
                      </select>
                    </td>
                    <td><Pill value={u.is_active ? "active" : "inactive"} /></td>
                    <td className="actions">
                      {u.id !== me?.id && (
                        <button className="btn ghost small" disabled={busy} onClick={() => update(u, { is_active: !u.is_active }, u.is_active ? "User deactivated" : "User activated")}>
                          {u.is_active ? "Deactivate" : "Activate"}
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Async>
      {form && (
        <Modal title="New user" onClose={() => setForm(null)}>
          <form onSubmit={create} noValidate className="stack">
            <Field label="Full name" error={errors.name}>{(p) => <input {...p} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />}</Field>
            <Field label="Email" error={errors.email}>{(p) => <input {...p} type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />}</Field>
            <Field label="Initial password" error={errors.password}>{(p) => <input {...p} type="password" autoComplete="new-password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />}</Field>
            <Field label="Role">
              {(p) => (
                <select {...p} value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value as Role })}>
                  {ROLES.map((r) => <option key={r} value={r}>{ROLE_LABEL[r]}</option>)}
                </select>
              )}
            </Field>
            <div className="form-actions">
              <button type="button" className="btn ghost" onClick={() => setForm(null)}>Cancel</button>
              <button className="btn" disabled={busy}>Create user</button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
