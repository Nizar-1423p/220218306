import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useId,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { ApiError } from "./api";

// ---------- async data hook
export function useLoad<T>(loader: () => Promise<T>, deps: unknown[]) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [tick, setTick] = useState(0);
  const loaderRef = useRef(loader);
  loaderRef.current = loader;

  useEffect(() => {
    let alive = true;
    setLoading(true);
    loaderRef
      .current()
      .then((d) => alive && (setData(d), setError(null)))
      .catch((e) => alive && setError(e instanceof ApiError ? e.message : "Something went wrong"))
      .finally(() => alive && setLoading(false));
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick]);

  return { data, error, loading, reload: useCallback(() => setTick((t) => t + 1), []) };
}

export function Async<T>({
  state,
  children,
  empty,
}: {
  state: { data: T | null; error: string | null; loading: boolean; reload: () => void };
  children: (data: T) => ReactNode;
  empty?: (data: T) => boolean;
}) {
  if (state.loading && !state.data) return <div className="state" role="status">Loading…</div>;
  if (state.error)
    return (
      <div className="state error" role="alert">
        {state.error}{" "}
        <button className="btn ghost" onClick={state.reload}>
          Retry
        </button>
      </div>
    );
  if (state.data === null) return null;
  if (empty?.(state.data)) return null;
  return <>{children(state.data)}</>;
}

export const EmptyState = ({ children }: { children: ReactNode }) => <div className="state">{children}</div>;

// ---------- toasts
interface Toast {
  id: number;
  kind: "ok" | "err";
  text: string;
}
const ToastCtx = createContext<(kind: Toast["kind"], text: string) => void>(() => undefined);
export const useToast = () => useContext(ToastCtx);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);
  const push = useCallback((kind: Toast["kind"], text: string) => {
    const id = Date.now() + Math.random();
    setToasts((t) => [...t, { id, kind, text }]);
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 4500);
  }, []);
  return (
    <ToastCtx.Provider value={push}>
      {children}
      <div className="toasts" aria-live="polite">
        {toasts.map((t) => (
          <div key={t.id} className={`toast ${t.kind}`} role={t.kind === "err" ? "alert" : "status"}>
            {t.text}
          </div>
        ))}
      </div>
    </ToastCtx.Provider>
  );
}

/** Run an async action, show a toast on success/failure. Returns true when it succeeded. */
export function useAction() {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const run = useCallback(
    async (fn: () => Promise<unknown>, okText?: string) => {
      setBusy(true);
      try {
        await fn();
        if (okText) toast("ok", okText);
        return true;
      } catch (e) {
        toast("err", e instanceof ApiError ? e.message : "Something went wrong");
        return false;
      } finally {
        setBusy(false);
      }
    },
    [toast],
  );
  return { run, busy };
}

// ---------- modal
export function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  const titleId = useId();
  const ref = useRef<HTMLDivElement>(null);
  // Parents pass a new onClose function on every render. Keep the latest one in a ref so the
  // effect below runs only when the dialog opens; otherwise every keystroke would move focus away.
  const closeRef = useRef(onClose);
  closeRef.current = onClose;
  useEffect(() => {
    const prev = document.activeElement as HTMLElement | null;
    const first = ref.current?.querySelector<HTMLElement>("form input, form select, form textarea");
    (first ?? ref.current?.querySelector<HTMLElement>("input, select, textarea, button"))?.focus();
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && closeRef.current();
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("keydown", onKey);
      prev?.focus();
    };
  }, []);
  return (
    <div className="overlay" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="modal" role="dialog" aria-modal="true" aria-labelledby={titleId} ref={ref}>
        <div className="modal-head">
          <h2 id={titleId}>{title}</h2>
          <button className="btn ghost" onClick={onClose} aria-label="Close">
            ✕
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}

// ---------- form field
export function Field({
  label,
  error,
  children,
}: {
  label: string;
  error?: string;
  children: (props: { id: string; "aria-invalid": boolean; "aria-describedby"?: string }) => ReactNode;
}) {
  const id = useId();
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {children({ id, "aria-invalid": !!error, "aria-describedby": error ? `${id}-err` : undefined })}
      {error && (
        <div id={`${id}-err`} className="field-error">
          {error}
        </div>
      )}
    </div>
  );
}

// ---------- pills
const LABELS: Record<string, string> = {
  waiting_for_tests: "Waiting for tests",
  not_run: "Not run",
  on_hold: "On hold",
  in_progress: "In progress",
  todo: "To do",
};
export const label = (v: string) => LABELS[v] ?? v.charAt(0).toUpperCase() + v.slice(1);

const TONE: Record<string, string> = {
  verified: "good",
  passed: "good",
  done: "good",
  completed: "good",
  active: "info",
  in_progress: "info",
  failed: "bad",
  critical: "bad",
  high: "warn",
  waiting_for_tests: "warn",
  on_hold: "warn",
};
export const Pill = ({ value }: { value: string }) => <span className={`pill ${TONE[value] ?? "neutral"}`}>{label(value)}</span>;

export function Progress({ value, name }: { value: number; name: string }) {
  return (
    <div className="progress" role="progressbar" aria-label={name} aria-valuenow={Math.round(value)} aria-valuemin={0} aria-valuemax={100}>
      <div style={{ width: `${Math.min(100, Math.max(0, value))}%` }} />
    </div>
  );
}

export function Ring({ value, label: text, name }: { value: number; label: string; name: string }) {
  const pct = Math.min(100, Math.max(0, value));
  const c = 2 * Math.PI * 22;
  return (
    <div className="ring" role="img" aria-label={name}>
      <svg width="56" height="56" viewBox="0 0 56 56" aria-hidden="true">
        <circle cx="28" cy="28" r="22" fill="none" stroke="#ece7dd" strokeWidth="7" />
        <circle cx="28" cy="28" r="22" fill="none" stroke="#0f766e" strokeWidth="7" strokeLinecap="round" strokeDasharray={`${(c * pct) / 100} ${c}`} transform="rotate(-90 28 28)" />
      </svg>
      <span>{text}</span>
    </div>
  );
}

export const fmtDate = (s: string | null) => (s ? new Date(s).toLocaleDateString(undefined, { dateStyle: "medium" }) : "—");
export const fmtDateTime = (s: string) => new Date(s).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
