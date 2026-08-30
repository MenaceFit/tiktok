import { cn } from "@/lib/utils";
import type { HTMLAttributes } from "react";

type Tone = "neutral" | "accent" | "green" | "amber" | "red" | "violet" | "cyan";

const TONE_CLASSES: Record<Tone, string> = {
  neutral: "bg-white/5 text-base-muted border-base-border",
  accent: "bg-accent/15 text-accent border-accent/30",
  green: "bg-signal-green/15 text-signal-green border-signal-green/30",
  amber: "bg-signal-amber/15 text-signal-amber border-signal-amber/30",
  red: "bg-signal-red/15 text-signal-red border-signal-red/30",
  violet: "bg-signal-violet/15 text-signal-violet border-signal-violet/30",
  cyan: "bg-signal-cyan/15 text-signal-cyan border-signal-cyan/30",
};

export function Badge({
  tone = "neutral",
  className,
  ...props
}: HTMLAttributes<HTMLSpanElement> & { tone?: Tone }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium whitespace-nowrap",
        TONE_CLASSES[tone],
        className
      )}
      {...props}
    />
  );
}
