// Small presentational primitives shared across pages. Keeping them here avoids
// repeating Tailwind soup in every page and keeps the shell visually consistent.

export function Card({
  title,
  children,
  action,
}: {
  title?: string;
  children: React.ReactNode;
  action?: React.ReactNode;
}) {
  return (
    <div className="rounded-2xl border border-surface-border bg-surface-soft p-5">
      {(title || action) && (
        <div className="mb-4 flex items-center justify-between">
          {title && <h2 className="text-sm font-semibold text-white">{title}</h2>}
          {action}
        </div>
      )}
      {children}
    </div>
  );
}

export function Stat({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div className="rounded-2xl border border-surface-border bg-surface-soft p-5">
      <div className="text-xs uppercase tracking-wide text-slate-500">{label}</div>
      <div className="mt-2 text-2xl font-semibold text-white">{value}</div>
      {hint && <div className="mt-1 text-xs text-slate-500">{hint}</div>}
    </div>
  );
}

export function Badge({ children, tone = "default" }: { children: React.ReactNode; tone?: "default" | "success" | "warning" | "error" }) {
  const tones: Record<string, string> = {
    default: "bg-slate-500/15 text-slate-300",
    success: "bg-emerald-500/15 text-emerald-400",
    warning: "bg-amber-500/15 text-amber-400",
    error: "bg-red-500/15 text-red-400",
  };
  return (
    <span className={`inline-flex rounded-full px-2 py-0.5 text-xs font-medium ${tones[tone]}`}>
      {children}
    </span>
  );
}

export function PlaceholderPanel({ title, note }: { title: string; note: string }) {
  return (
    <div className="rounded-2xl border border-dashed border-surface-border bg-surface-soft/50 p-10 text-center">
      <div className="text-sm font-medium text-slate-300">{title}</div>
      <p className="mx-auto mt-2 max-w-md text-xs text-slate-500">{note}</p>
    </div>
  );
}

// --- Phase 7 design-system additions ----------------------------------------

type ButtonVariant = "primary" | "ghost" | "danger" | "subtle";

export function Button({
  children,
  variant = "primary",
  size = "md",
  className = "",
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: ButtonVariant; size?: "sm" | "md" }) {
  const variants: Record<ButtonVariant, string> = {
    primary: "bg-brand-600 text-white hover:bg-brand-500",
    ghost: "border border-surface-border text-slate-300 hover:border-brand-500",
    danger: "border border-red-500/40 bg-red-500/10 text-red-300 hover:bg-red-500/20",
    subtle: "bg-surface text-slate-300 hover:bg-surface-border",
  };
  const sizes = { sm: "px-2.5 py-1 text-xs", md: "px-3.5 py-2 text-sm" };
  return (
    <button
      className={`inline-flex items-center justify-center gap-1.5 rounded-lg font-medium transition disabled:opacity-50 ${variants[variant]} ${sizes[size]} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}

// A generic status badge (consolidates the per-section badge variants).
const STATUS_TONE: Record<string, string> = {
  // execution / ai
  COMPLETED: "bg-emerald-500/15 text-emerald-400",
  RUNNING: "bg-sky-500/15 text-sky-400",
  QUEUED: "bg-slate-500/15 text-slate-300",
  BLOCKED: "bg-amber-500/15 text-amber-400",
  WAITING_APPROVAL: "bg-amber-500/15 text-amber-400",
  WAITING: "bg-amber-500/15 text-amber-400",
  PAUSED: "bg-slate-500/15 text-slate-300",
  RETRYING: "bg-amber-500/15 text-amber-400",
  FAILED: "bg-red-500/15 text-red-400",
  CANCELLED: "bg-slate-500/15 text-slate-400",
  ARCHIVED: "bg-slate-500/15 text-slate-500",
  // health
  healthy: "bg-emerald-500/15 text-emerald-400",
  warning: "bg-amber-500/15 text-amber-400",
  critical: "bg-red-500/15 text-red-400",
  offline: "bg-red-500/15 text-red-400",
  active: "bg-emerald-500/15 text-emerald-400",
  draft: "bg-slate-500/15 text-slate-300",
  pending: "bg-amber-500/15 text-amber-400",
};

export function StatusBadge({ status }: { status: string }) {
  const cls = STATUS_TONE[status] ?? "bg-slate-500/15 text-slate-300";
  return <span className={`inline-flex rounded-full px-2 py-0.5 text-xs font-medium ${cls}`}>{status}</span>;
}

export function Skeleton({ className = "" }: { className?: string }) {
  return <div className={`animate-pulse rounded-lg bg-surface-border/60 ${className}`} />;
}

export function EmptyState({ icon = "📭", title, note }: { icon?: string; title: string; note?: string }) {
  return (
    <div className="rounded-2xl border border-dashed border-surface-border bg-surface-soft/40 p-10 text-center">
      <div className="text-2xl">{icon}</div>
      <div className="mt-2 text-sm font-medium text-slate-300">{title}</div>
      {note && <p className="mx-auto mt-1 max-w-md text-xs text-slate-500">{note}</p>}
    </div>
  );
}

export function MetricCard({ label, value, delta, tone = "default" }: { label: string; value: string; delta?: string; tone?: "default" | "success" | "warning" | "error" }) {
  const toneCls = { default: "text-white", success: "text-emerald-400", warning: "text-amber-400", error: "text-red-400" }[tone];
  return (
    <div className="rounded-2xl border border-surface-border bg-surface-soft p-4">
      <div className="text-xs uppercase tracking-wide text-slate-500">{label}</div>
      <div className={`mt-2 text-2xl font-semibold ${toneCls}`}>{value}</div>
      {delta && <div className="mt-1 text-xs text-slate-500">{delta}</div>}
    </div>
  );
}

export function ProgressBar({ value, tone = "bg-brand-600" }: { value: number; tone?: string }) {
  return (
    <div className="h-2 w-full overflow-hidden rounded-full bg-surface">
      <div className={`h-full ${tone}`} style={{ width: `${Math.min(100, Math.max(0, value * 100))}%` }} />
    </div>
  );
}
