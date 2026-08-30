import { AlertTriangle, Loader2 } from "lucide-react";

export function LoadingBlock({ label = "Loading data…" }: { label?: string }) {
  return (
    <div className="flex items-center gap-2 rounded-2xl border border-base-border bg-base-panel px-5 py-8 text-sm text-base-muted">
      <Loader2 size={16} className="animate-spin" />
      {label}
    </div>
  );
}

export function ErrorBlock({ message }: { message: string }) {
  return (
    <div className="flex items-start gap-2 rounded-2xl border border-signal-red/30 bg-signal-red/10 px-5 py-4 text-sm text-signal-red">
      <AlertTriangle size={16} className="mt-0.5 shrink-0" />
      <span>{message}</span>
    </div>
  );
}

export function EmptyBlock({ message }: { message: string }) {
  return (
    <div className="rounded-2xl border border-dashed border-base-border px-5 py-8 text-center text-sm text-base-muted">
      {message}
    </div>
  );
}
