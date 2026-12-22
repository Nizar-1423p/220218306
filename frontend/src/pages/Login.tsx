import { useState, type FormEvent } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { ApiError } from "../api";
import { useAuth } from "../auth";
import { Field } from "../ui";

export default function Login() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [errors, setErrors] = useState<{ email?: string; password?: string; form?: string }>({});
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to="/" replace />;

  async function submit(e: FormEvent) {
    e.preventDefault();
    const next: typeof errors = {};
    if (!/^\S+@\S+\.\S+$/.test(email)) next.email = "Enter a valid email address";
    if (!password) next.password = "Enter your password"; // pragma: allowlist secret
    setErrors(next);
    if (next.email || next.password) return;
    setBusy(true);
    try {
      await login(email.trim(), password);
      navigate("/", { replace: true });
    } catch (err) {
      setErrors({ form: err instanceof ApiError ? err.message : "Sign in failed" });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="login">
      <section className="hero">
        <div className="brand" style={{ padding: 0 }}>SprintProof</div>
        <div>
          <h1>From requirement to verified, in one place.</h1>
          <p>Plan projects, write requirements, run sprints and prove every feature with tests.</p>
        </div>
        <div className="row">
          <span className="pill neutral">Project Manager</span>
          <span className="pill neutral">Business Analyst</span>
          <span className="pill neutral">QA Analyst</span>
        </div>
      </section>
      <section className="panel">
        <form onSubmit={submit} noValidate aria-label="Sign in">
          <div>
            <h2>Sign in</h2>
            <div className="sub">Use the account your project manager created for you.</div>
          </div>
          {errors.form && <div className="state error" role="alert">{errors.form}</div>}
          <Field label="Email" error={errors.email}>
            {(p) => <input {...p} type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} />}
          </Field>
          <Field label="Password" error={errors.password}>
            {(p) => <input {...p} type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} />}
          </Field>
          <button className="btn" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
          <div className="sub" style={{ textAlign: "center" }}>No self-registration. Ask your project manager for access.</div>
        </form>
      </section>
    </div>
  );
}
