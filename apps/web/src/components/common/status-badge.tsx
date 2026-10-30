const STATUS_STYLES: Record<string, string> = {
  COMPLETED: "bg-emerald-50 text-success",
  RUNNING: "bg-blue-50 text-primary",
  WAITING_APPROVAL: "bg-amber-50 text-warning",
  PAUSED: "bg-slate-100 text-muted",
  FAILED: "bg-red-50 text-danger",
  CANCELLED: "bg-slate-100 text-muted",
  published: "bg-emerald-50 text-success",
  draft: "bg-slate-100 text-muted",
  paused: "bg-amber-50 text-warning",
};

export function StatusBadge({ status }: { status: string }) {
  const style = STATUS_STYLES[status] ?? "bg-slate-100 text-muted";
  return (
    <span className={`inline-flex rounded px-2 py-0.5 text-xs font-medium ${style}`}>
      {status}
    </span>
  );
}
